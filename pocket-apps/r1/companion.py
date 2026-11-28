"""Pocket Companion v1, a bounded UTF-8 newline JSON transport.

Both peers send {"v":1,"type":"hello","name":"Pocket","session":"boot1"}
on connect and every 10 s. One frame fits in 1024 bytes before LF. Frames:
 msg: id, body, optional sender/time. Receiver replies ack: id.
 notice: id, sender, title, body, optional time. Receiver replies ack: id.
 weather: data {place,temp_c,condition,high_c,low_c,humidity,forecast,updated}.
 An optional id requests an ack after a valid weather reading has been applied.
 forecast is a list of [day,low_c,high_c]. New weather replaces the prior value.

Call tick() frequently. Pass serial RX bytes to feed(). writer(bytes) sends
serial TX (return a byte count, None on success, or raise OSError).
Use a dedicated serial stream rather than multiplexing a console. Applications
may construct a new Companion(name/session optional) per power cycle.
Read flags, messaging history and latest weather live in bounded RAM.
"""
import json

MAX_LINE = 1024
MAX_HISTORY = 16
ACK_MS = 5000
HEARTBEAT_MS = 10000
IDLE_MS = 35000


def _session_id(now_ms):
    try:
        import os
        return "p" + "".join("%02x" % b for b in os.urandom(8))
    except (ImportError, AttributeError, OSError):
        import time
        # Some minimal ports omit urandom. The caller can pass a board boot ID.
        cycles = getattr(time, "ticks_cpu", now_ms)()
        return "p%08x%08x" % (int(time.time()) & 0xffffffff, cycles & 0xffffffff)


def _string(value, limit, allow_empty=False):
    if not isinstance(value, str) or len(value) > limit:
        return None
    # Plain text is rendered on a small bitmap display, including wrapped lines.
    value = value.strip()
    if (not value and not allow_empty) or any(ord(c) < 32 and c != "\n" for c in value):
        return None
    return value


def _number(value, low, high):
    return type(value) in (float, int) and low <= value <= high


def _reading(data):
    if not isinstance(data, dict):
        return None
    result = {}
    for field, length in (("place", 40), ("condition", 48), ("updated", 40)):
        value = _string(data.get(field), length)
        if value is None:
            return None
        result[field] = value
    if "source" in data:
        source = _string(data["source"], 24)
        if source is None:
            return None
        result["source"] = source
    for field in ("temp_c", "high_c", "low_c", "humidity"):
        value = data.get(field)
        bounds = (0, 100) if field == "humidity" else (-100, 100)
        if not _number(value, bounds[0], bounds[1]):
            return None
        result[field] = value
    if result["low_c"] > result["high_c"]:
        return None
    days = data.get("forecast", [])
    if not isinstance(days, (tuple, list)) or len(days) > 7:
        return None
    result["forecast"] = []
    for row in days:
        if not isinstance(row, (tuple, list)) or len(row) != 3:
            return None
        label = _string(row[0], 12)
        if not label or not _number(row[1], -100, 100) or not _number(row[2], row[1], 100):
            return None
        result["forecast"].append((label, row[1], row[2]))
    return result


class Companion:
    def __init__(self, now_ms, writer=None, demo=False, name="Pocket", session=None):
        self.now_ms = now_ms
        self.writer = writer
        self.demo = bool(demo)
        self.name = _string(name, 24) or "Pocket"
        self.session = _string(session, 24) or ("preview" if self.demo else _session_id(now_ms))
        self.peer = ""
        self.peer_session = ""
        self.online = False
        self.last_seen = 0
        self.last_hello = now_ms() - HEARTBEAT_MS
        self.rx = 0
        self.tx = 0
        self.invalid = 0
        self.weather = None
        self.notices = []
        self.messages = []
        self._seen = []
        self._pending = {}
        self._echoes = []
        self._line = bytearray()
        self._discard = False
        self._next_id = 0
        self.last_error = ""
        if self.demo:
            self._demo_seed()

    def _demo_seed(self):
        self._receive({"v": 1, "type": "hello", "name": "Echo relay", "session": "local"})
        for key, sender, title, body, stamp in (
            ("n1", "Power", "Charge complete", "The bench charger finished its cycle.", "08:14"),
            ("n2", "Weather", "Forecast updated", "Clouds give way to clearer skies after midday.", "09:32"),
            ("n3", "Field desk", "Survey ready", "The north trail survey is ready to review. Check the first waypoint before departure.", "09:41"),
        ):
            self._receive({"v": 1, "type": "notice", "id": key, "sender": sender,
                           "title": title, "body": body, "time": stamp})
        self.notices[-1]["read"] = True
        self._receive({"v": 1, "type": "msg", "id": "echo0", "body": "Channel open. Send a check-in.",
                       "sender": "Echo relay", "time": "09:42"})
        self._receive({"v": 1, "type": "weather", "data": {
            "place": "Lakeside", "temp_c": 18, "condition": "Partly cloudy", "high_c": 21,
            "low_c": 12, "humidity": 64, "updated": "09:32 DEMO",
            "forecast": [["MON", 12, 21], ["TUE", 11, 18], ["WED", 14, 23], ["THU", 13, 20]]}})

    def disconnect(self):
        self.online = False
        self.peer = ""
        self.peer_session = ""
        for msg in self.messages:
            if msg["status"] == "sending":
                msg["status"] = "offline"
        self._pending.clear()
        self._echoes = []
        self._line = bytearray()
        self._discard = False

    def _write(self, frame):
        if not self.demo and self.writer is None:
            return False
        try:
            if not self.demo:
                raw = (json.dumps(frame) + "\n").encode("utf-8")
                if len(raw) > MAX_LINE + 1:
                    raise ValueError("Message exceeds wire limit")
                offset = 0
                while offset < len(raw):
                    count = self.writer(raw[offset:])
                    if count is None:
                        break
                    if type(count) is not int or not 0 < count <= len(raw) - offset:
                        raise OSError("Serial write stalled")
                    offset += count
        except ValueError:
            self.last_error = "Message too long"
            return False
        except OSError:
            self.disconnect()
            self.last_error = "Serial write failed"
            return False
        self.tx += 1
        return True

    def feed(self, chunk):
        """Consume any partial or multiple frames. Discard oversized lines through LF."""
        for byte in chunk:
            if byte == 10:
                line = self._line
                discarded = self._discard
                self._line = bytearray()
                self._discard = False
                if not discarded and line:
                    try:
                        packet = json.loads(line.decode("utf-8"))
                        if not self._receive(packet):
                            self.invalid += 1
                    except (ValueError, TypeError, RuntimeError):
                        self.invalid += 1
            elif not self._discard:
                if len(self._line) < MAX_LINE:
                    self._line.append(byte)
                else:
                    self.invalid += 1
                    self._line = bytearray()
                    self._discard = True

    def _seen_id(self, kind, ident):
        key = (self.peer_session, kind, ident)
        if key in self._seen:
            return True
        self._seen.append(key)
        if len(self._seen) > 2 * MAX_HISTORY:
            self._seen.pop(0)
        return False

    def _room(self):
        if len(self.messages) >= MAX_HISTORY:
            for i, message in enumerate(self.messages):
                if message["status"] != "sending":
                    self.messages.pop(i)
                    return True
            return False
        return True

    def _receive(self, frame):
        if not isinstance(frame, dict) or type(frame.get("v")) is not int or frame["v"] != 1:
            return False
        kind = frame.get("type")
        answer_hello = False
        weather_id = None
        if kind == "hello":
            who = _string(frame.get("name"), 24)
            session = _string(frame.get("session", who), 24)
            if not who or not session:
                return False
            if self.online and self.peer_session and session != self.peer_session:
                self.disconnect()
            answer_hello = self.peer_session != session
            self.peer, self.peer_session = who, session
        elif kind == "weather":
            if "id" in frame:
                weather_id = _string(frame["id"], 40)
                if not weather_id:
                    return False
            reading = _reading(frame.get("data"))
            if reading is None:
                return False
            self.weather = reading
        elif kind in ("msg", "notice", "ack"):
            ident = _string(frame.get("id"), 40)
            if not ident:
                return False
            if kind == "ack":
                if ident in self._pending:
                    del self._pending[ident]
                    for msg in self.messages:
                        if msg["out"] and msg["id"] == ident:
                            msg["status"] = "delivered"
                            break
            else:
                body = _string(frame.get("body"), 200)
                sender = _string(frame.get("sender", self.peer or "Companion"), 24)
                stamp = _string(frame.get("time", ""), 12, True)
                title = _string(frame.get("title"), 64) if kind == "notice" else ""
                if body is None or not sender or stamp is None or title is None:
                    return False
                unique_key = (self.peer_session, kind, ident)
                if kind == "msg" and unique_key not in self._seen and not self._room():
                    return False
                if not self._seen_id(kind, ident):
                    if kind == "notice":
                        self.notices.insert(0, {"id": ident, "key": unique_key, "title": title, "body": body,
                                               "sender": sender, "time": stamp, "read": False})
                        if len(self.notices) > MAX_HISTORY:
                            self.notices.pop()
                    else:
                        self.messages.append({"id": ident, "body": body, "sender": sender, "time": stamp,
                                              "out": False, "status": "received"})
                self.last_seen = self.now_ms()
                self.online = True
                self.rx += 1
                self._write({"v": 1, "type": "ack", "id": ident})
                return True
        else:
            return False
        self.rx += 1
        self.last_seen = self.now_ms()
        self.online = True
        if weather_id:
            self._write({"v": 1, "type": "ack", "id": weather_id})
        elif answer_hello and self.writer is not None and not self.demo:
            self.last_hello = self.last_seen
            self._write({"v": 1, "type": "hello", "name": self.name, "session": self.session})
        return True

    def send(self, body):
        body = _string(body, 120)
        self.last_error = ""
        if not self.online or (self.writer is None and not self.demo):
            self.last_error = "Link offline"
            return None
        if not body:
            self.last_error = "Enter a message"
            return None
        if len(self._pending) >= 8 or not self._room():
            self.last_error = "Waiting for delivery"
            return None
        self._next_id += 1
        ident = self.session + "-" + str(self._next_id)
        msg = {"id": ident, "body": body, "out": True, "status": "sending", "sender": self.name, "time": ""}
        now = self.now_ms()
        self.messages.append(msg)
        self._pending[ident] = now + ACK_MS
        if not self._write({"v": 1, "type": "msg", "id": ident, "sender": self.name, "body": body}):
            msg["status"] = "failed"
            self._pending.pop(ident, None)
            return None
        if self.demo:
            self._echoes.append((now + 300, {"v": 1, "type": "ack", "id": ident}))
            self._echoes.append((now + 650, {"v": 1, "type": "msg", "id": "e-" + ident,
                                              "sender": "Echo relay", "body": "Echo: " + body}))
        return ident

    def tick(self):
        now = self.now_ms()
        if self.demo:
            self.last_seen = now
            while self._echoes and self._echoes[0][0] <= now:
                self._receive(self._echoes.pop(0)[1])
        else:
            if self.online and now - self.last_seen >= IDLE_MS:
                self.disconnect()
            if self.writer is not None and now - self.last_hello >= HEARTBEAT_MS:
                self.last_hello = now
                self._write({"v": 1, "type": "hello", "name": self.name, "session": self.session})
        for ident in list(self._pending):
            if now >= self._pending[ident]:
                del self._pending[ident]
                for msg in self.messages:
                    if msg["out"] and msg["id"] == ident:
                        msg["status"] = "timeout"
                        break

    def unread(self):
        return sum(1 for item in self.notices if not item["read"])
