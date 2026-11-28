"""Run from the bundle with its r1 directory on PYTHONPATH or MICROPYPATH."""
import json
from companion import Companion, MAX_LINE
from messenger import Comms, Inbox


class Clock:
    time = 1000

    def now_ms(self):
        return self.time


def packet(**fields):
    fields["v"] = 1
    return (json.dumps(fields) + "\n").encode("utf-8")


clock = Clock()
port = []
link = Companion(clock.now_ms, port.append, session="p")
assert not link.online and link.weather is None and not link.send("hi")
link.tick()
assert json.loads(port[-1].decode())["type"] == "hello"
hello = packet(type="hello", name="Desk", session="d1")
link.feed(hello[:3])
assert not link.online
link.feed(hello[3:])
assert link.online and link.peer == "Desk"
notice = packet(type="notice", sender="Bench", title="Test", body="Hello", id="1")
link.feed(notice + notice)
assert link.unread() == 1 and len(link.notices) == 1
assert json.loads(port[-1].decode())["type"] == "ack"
clock.link = link
clock.demo = False
inbox = Inbox(clock)
inbox.input("a")
assert not link.unread() and inbox.detail
inbox.input("a")
assert link.unread() == 1 and inbox.detail is None
inbox.input("b")
assert inbox.only_unread
inbox.input("a")
inbox.input("right")
link.feed(notice)
assert not link.notices
link.feed(b"{" + b"x" * (MAX_LINE + 4) + b"\n{\n" + hello)
assert link.invalid == 2 and link.peer == "Desk"

msg = link.send("Status check")
assert msg and link.messages[-1]["status"] == "sending"
link.feed(packet(type="ack", id=msg))
assert link.messages[-1]["status"] == "delivered"
msg = link.send("Lost")
clock.time += 5000
link.tick()
assert link.messages[-1]["status"] == "timeout"
clock.time += 31000
link.tick()
assert not link.online
for i in range(18):
    link.feed(packet(type="msg", body="Hello", id=str(i)))
assert len(link.messages) == 16
link.feed(packet(type="weather", data={"place": "Ridge", "low_c": 1, "high_c": 10, "temp_c": 8,
                                        "condition": "Fog", "humidity": 94, "forecast": [["Fri", 1, 7]], "updated": "11:00"}))
assert link.weather["place"] == "Ridge"
link.feed(packet(type="weather", data={"place": 4}))
assert link.weather["place"] == "Ridge" and link.invalid == 3

# A cable-like pair with both fragmented RX and partial writes.
a = Companion(clock.now_ms, name="A", session="a")
b = Companion(clock.now_ms, name="B", session="b")
def to(peer, data):
    peer.feed(data[:5])
    return min(5, len(data))
a.writer = lambda data: to(b, data)
b.writer = lambda data: to(a, data)
a.tick()
b.tick()
assert a.peer == "B" and b.peer == "A"
assert a.send("Delivered over the link")
assert b.messages[-1]["body"] == "Delivered over the link"
assert a.messages[-1]["status"] == "delivered"
a.writer = lambda data: 0
assert a.send("Broken write") is None and not a.online

clock.demo = True
clock.link = Companion(clock.now_ms, demo=True)
comms = Comms(clock)
comms.input("a")
comms.input("a")
comms.input("a")
assert comms.mode == "thread" and clock.link.messages[-1]["status"] == "sending"
clock.time += 301
clock.link.tick()
assert clock.link.messages[-1]["status"] == "delivered"
clock.time += 350
clock.link.tick()
assert clock.link.messages[-1]["body"] == "Echo: Checking in."
for k in ("a","up","a","a","left","up","a","a"):
    comms.input(k)
assert comms.mode == "thread" and clock.link.messages[-1]["body"] == "A"
print("PASS companion serial, idempotence, bounds, inbox state, two peers, demo echo, custom keyboard")
