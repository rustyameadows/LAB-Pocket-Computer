"""Pocket instruments. Hardware samples and side effects come from the service adapter."""
import math

from visual import PAPER, INK, ACCENT, MUTED, RULE, DIM, GRID

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTH = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TAU = 6.283185307179586


def _limit(value, low, high):
    return max(low, min(high, value))


def _number(value):
    return isinstance(value, (int, float)) and value == value


def _read(reader):
    try:
        return reader()
    except (OSError, ValueError, RuntimeError):
        return None


def _fit(c, x, y, text, width, color, size=2):
    if size > 1 and c.measure(text, size) > width:
        size = 1
    if c.measure(text, size) > width:
        while text and c.measure(text + "...", size) > width:
            text = text[:-1]
        text += "..."
    c.text(x, y, text, color, size)


def _polar(cx, cy, fraction, radius):
    angle = fraction * TAU
    return cx + math.sin(angle) * radius, cy - math.cos(angle) * radius


def _ray(c, cx, cy, fraction, inside, outside, color, width):
    x, y = _polar(cx, cy, fraction, inside)
    ex, ey = _polar(cx, cy, fraction, outside)
    c.line(x, y, ex, ey, color, width)


def _missing(c, service, detail):
    c.rect(12, 61, 216, 70, ACCENT)
    c.circle(120, 96, 18, INK, 1.4)
    c.line(107, 109, 133, 83, INK, 1.4)
    c.text(12, 149, service, INK, 2)
    c.text(12, 175, detail, MUTED)


class Clock:
    def __init__(self, services):
        self.services = services
        self.face = 0
        self.hour24 = True

    def input(self, key):
        if key in ("left", "right"):
            self.face = (self.face + (1 if key == "right" else -1)) % 3
        elif key == "a":
            self.hour24 = not self.hour24

    def draw(self, c):
        stamp = _read(self.services.clock)
        c.header("Time", "Clock")
        if not stamp or len(stamp) < 7 or not (1 <= stamp[1] <= 12):
            _missing(c, "RTC offline", "Waiting for local time")
        else:
            year, month, day, hour, minute, second, weekday = stamp[:7]
            h = hour if self.hour24 else (hour % 12 or 12)
            mode = "24h" if self.hour24 else ("AM" if hour < 12 else "PM")
            tm = "%02d:%02d" % (h, minute)
            date = "%s %02d %s" % (WEEK[weekday % 7], day, MONTH[month - 1])
            if self.face == 0:
                c.text(12, 50, date, INK, 2)
                c.right(228, 55, mode, MUTED)
                c.rect(0, 76, 240, 76, ACCENT)
                c.center(120, 87, tm, INK, 7)
                c.text(12, 166, "Seconds", MUTED)
                c.right(228, 161, "%02d" % second, INK, 2)
                for n in range(60):
                    x = 12 + n * 215 / 59
                    height = 15 if n % 5 == 0 else 7
                    c.line(x, 200 - height, x, 200, INK if n <= second else RULE, 1)
                x = 12 + second * 215 / 59
                c.disc(x, 181, 1.8, INK)
            elif self.face == 1:
                cx, cy = 80, 130
                c.circle(cx, cy, 68, INK, 0.8)
                for n in range(60):
                    major = n % 5 == 0
                    _ray(c, cx, cy, n / 60, 57 if major else 63.5, 65.5,
                         INK if major else MUTED, 1.7 if major else 0.65)
                for number, x, y in (("12", cx, cy - 47), ("3", cx + 46, cy - 3),
                                     ("6", cx, cy + 41), ("9", cx - 46, cy - 3)):
                    c.center(x, y, number, MUTED)
                _ray(c, cx, cy, (hour % 12 + minute / 60) / 12, -3, 33, INK, 3.7)
                _ray(c, cx, cy, (minute + second / 60) / 60, -4, 48, INK, 2.3)
                _ray(c, cx, cy, second / 60, -10, 55, MUTED, 0.8)
                ex, ey = _polar(cx, cy, second / 60, 54)
                c.disc(ex, ey, 2.8, INK)
                c.disc(ex, ey, 1.8, ACCENT)
                c.disc(cx, cy, 3.4, INK)
                c.disc(cx, cy, 1.3, ACCENT)
                c.rect(157, 54, 71, 147, ACCENT)
                c.text(164, 64, WEEK[weekday % 7], INK)
                c.center(192.5, 82, "%02d" % day, INK, 5)
                c.center(192.5, 128, MONTH[month - 1], INK, 2)
                c.line(164, 155, 221, 155, INK, 0.55)
                c.text(164, 166, mode, INK)
                c.center(192.5, 180, tm, INK, 2)
            else:
                c.text(12, 51, tm, INK, 4)
                c.right(228, 54, date, INK)
                c.right(228, 72, mode, MUTED)
                for n in range(24):
                    x, y = 12 + n % 6 * 36, 96 + n // 6 * 27
                    if n <= hour:
                        c.rect(x, y, 33, 24, ACCENT if n == hour else INK)
                    else:
                        c.box(x, y, 33, 24, RULE)
                    c.center(x + 16, y + 8, "%02d" % n, PAPER if n < hour else INK)
        c.footer("L/R Face", "A 12/24h")


class Weather:
    def __init__(self, services):
        self.services = services
        self.forecast = False
        self.fahrenheit = False
        self.first = 0

    def input(self, key):
        if key in ("left", "right"):
            self.forecast = not self.forecast
        elif key == "a":
            self.fahrenheit = not self.fahrenheit
        elif self.forecast and key in ("up", "down"):
            self.first = max(0, self.first + (1 if key == "down" else -1))

    def temp(self, value):
        if not _number(value):
            return "--"
        return str(int(round(value * 9 / 5 + 32 if self.fahrenheit else value)))

    def sky(self, c, condition):
        cond = str(condition).lower()
        wet = any(word in cond for word in ("rain", "shower", "storm", "drizzle", "snow", "sleet"))
        fog = any(word in cond for word in ("fog", "haze", "mist"))
        cloud = wet or "cloud" in cond or "overcast" in cond
        sunny = "sun" in cond or "clear" in cond or "part" in cond
        c.rect(148, 50, 80, 86, ACCENT)
        if fog:
            for offset, length in ((-12, 30), (0, 43), (12, 33)):
                c.line(188 - length / 2, 93 + offset, 188 + length / 2, 93 + offset, INK, 2)
        elif sunny and not cloud:
            c.circle(188, 93, 13, INK, 2)
            for n in range(12):
                _ray(c, 188, 93, n / 12, 19, 25, INK, 1.7)
        elif cloud:
            if sunny:
                c.circle(198, 81, 10.5, INK, 1.6)
                for n in range(10):
                    _ray(c, 198, 81, n / 10, 14.5, 18, INK, 1.3)
            # A single continuous silhouette. Mask overlapping sun rays with the fill.
            cy = 94 if wet else 99
            c.disc(174, cy + 2, 9, INK)
            c.disc(186, cy - 4, 13, INK)
            c.disc(199, cy + 2, 9, INK)
            c.rect(174, cy + 2, 25, 9, INK)
            if "storm" in cond:
                c.line(189, 109, 183, 118, INK, 2)
                c.line(183, 118, 190, 118, INK, 2)
                c.line(190, 118, 185, 125, INK, 2)
            elif "snow" in cond:
                for x in (176, 186, 196):
                    c.disc(x, 114 + (x == 186) * 5, 1.7, INK)
            elif wet:
                for x in (178, 188, 198):
                    c.line(x, 111, x - 4, 119, INK, 1.6)
        else:
            c.center(188, 84, "--", INK, 3)

    def draw(self, c):
        demo = getattr(self.services, "weather_demo", self.services.demo)
        sample = _read(self.services.weather)
        provider = sample.get("source") if sample else None
        c.header("Demo feed" if demo else (provider or "Atmosphere"), "Weather")
        unit = "F" if self.fahrenheit else "C"
        if not sample:
            _missing(c, "No weather", "Awaiting a weather feed")
        elif self.forecast:
            rows = [r for r in (sample.get("forecast") or []) if isinstance(r, (tuple, list)) and len(r) >= 3]
            self.first = _limit(self.first, 0, max(0, len(rows) - 4))
            c.rect(12, 49, 216, 28, ACCENT)
            c.text(17, 55, "Forecast", INK, 2)
            c.right(223, 59, "Low / high °" + unit, INK)
            temps = [t for r in rows for t in r[1:3] if _number(t)]
            if not rows:
                c.text(12, 106, "No forecast received", MUTED)
            low, high = (min(temps), max(temps)) if temps else (0, 1)
            for n, item in enumerate(rows[self.first:self.first + 4]):
                y = 85 + n * 29
                _fit(c, 12, y, str(item[0]), 49, INK, 1)
                if all(_number(t) for t in item[1:3]):
                    c.line(66, y + 6, 137, y + 6, RULE, 1)
                    p = 71 / max(1, high - low)
                    a, b = 66 + (item[1] - low) * p, 66 + (item[2] - low) * p
                    c.line(a, y + 6, b, y + 6, INK, 2.7)
                c.right(183, y - 1, self.temp(item[1]), MUTED, 2)
                c.right(228, y - 1, self.temp(item[2]), INK, 2)
                c.line(12, y + 21, 228, y + 21, RULE, 0.6)
        else:
            place = str(sample.get("place") or "Weather station")
            _fit(c, 12, 54, place, 127, MUTED)
            value = self.temp(sample.get("temp_c"))
            size = 6 if c.measure(value, 6) <= 105 else 4
            c.text(10, 78, value, INK, size)
            c.text(13 + c.measure(value, size), 80, "°" + unit, INK, 2)
            condition = str(sample.get("condition") or "Unknown")
            self.sky(c, condition)
            _fit(c, 12, 144, condition, 216, INK)
            c.rect(0, 169, 240, 31, INK)
            for x, label, reading in ((12, "Low", self.temp(sample.get("low_c")) + "°"),
                                      (82, "High", self.temp(sample.get("high_c")) + "°"),
                                      (151, "Humidity", str(int(round(sample["humidity"]))) + "%" if _number(sample.get("humidity")) else "--")):
                c.text(x, 172, label, DIM)
                c.text(x, 183, reading, PAPER, 2)
        if sample and sample.get("updated"):
            _fit(c, 12, 206, "Updated " + str(sample["updated"]), 216, MUTED, 1)
        c.footer("L/R View", "A C/F" if not self.forecast else "U/D Scroll   A C/F")


class Battery:
    def __init__(self, services):
        self.services = services
        self.history = False

    def input(self, key):
        if key in ("left", "right", "a"):
            self.history = not self.history

    def draw(self, c):
        c.header("Demo gauge" if self.services.demo else "Power", "Battery")
        sample = _read(self.services.battery)
        if not sample or not _number(sample.get("percent")):
            _missing(c, "No telemetry", "Awaiting battery monitor")
        else:
            pct = _limit(int(sample["percent"]), 0, 100)
            charge = sample.get("charging")
            status = "Charging" if charge is True else ("On battery" if charge is False else "State unknown")
            if self.history:
                c.text(12, 54, "Charge trend", INK, 2)
                c.right(228, 54, str(pct) + "%", INK, 2)
                history = sample.get("history") or []
                points = [_limit(int(v), 0, 100) for v in history[-90:] if _number(v)]
                floor = min(90, min(points) // 10 * 10) if points else 0
                ceiling = min(100, max(floor + 10, (max(points) + 9) // 10 * 10)) if points else 100
                c.rect(12, 82, 216, 102, INK)
                c.text(17, 89, str(ceiling) + "%", PAPER)
                c.text(17, 169, str(floor) + "%", PAPER)
                x, y, w, h = 51, 92, 168, 82
                for i in range(5):
                    ly = y + i * h / 4
                    c.line(x, ly, x + w, ly, GRID, 0.55)
                prev = None
                for i, val in enumerate(points):
                    px = x + i * w / max(1, len(points) - 1)
                    py = y + h - (val - floor) * h / (ceiling - floor)
                    if prev:
                        c.line(prev[0], prev[1], px, py, ACCENT, 1.4)
                    prev = (px, py)
                if prev:
                    c.disc(prev[0], prev[1], 2.8, ACCENT)
                else:
                    c.center(133, 128, "Awaiting samples", PAPER)
                c.text(12, 194, "Older", MUTED)
                c.right(228, 194, "Latest", MUTED)
            else:
                c.rect(0, 49, 240, 78, ACCENT)
                c.text(12, 53, status, INK)
                c.text(10, 68, str(pct), INK, 7)
                c.text(15 + c.measure(str(pct), 7), 87, "%", INK, 3)
                # Each division corresponds to two percent; partially charged segments
                # remain visible without rounding an empty cell up to a full segment.
                for i in range(50):
                    x = 12 + i * 4.35
                    c.rect(x, 143, 2.6, 15, RULE)
                    filled = _limit(pct / 2 - i, 0, 1)
                    if filled:
                        c.rect(x, 143, 2.6, 15 * filled, INK)
                for val in (0, 25, 50, 75, 100):
                    x = 12 + 215 * val / 100
                    c.line(x, 161, x, 164.5, MUTED, 0.55)
                c.text(12, 169, "0%", MUTED)
                c.center(120, 169, "50%", MUTED)
                c.right(228, 169, "100%", MUTED)
                c.line(12, 186, 228, 186, RULE)
                c.text(12, 197, "Cell voltage", MUTED)
                mv = sample.get("mv")
                reading = ("%d.%03d V" % (int(mv) // 1000, int(mv) % 1000)) if _number(mv) else "-- V"
                c.right(228, 191, reading, INK, 2)
        c.footer("L/R View", "History" if self.history else "Gauge")


def _valid_preview(frame):
    return (isinstance(frame, (tuple, list)) and len(frame) == 3 and
            isinstance(frame[0], int) and isinstance(frame[1], int) and
            frame[0] > 0 and frame[1] > 0 and frame[2] is not None and
            len(frame[2]) >= frame[0] * frame[1])


class Camera:
    def __init__(self, services):
        self.services = services
        self.guide = False
        self.review = False
        self.saved = None
        self.notice = ""

    def input(self, key):
        if key in ("right", "left"):
            self.guide = not self.guide
        elif key == "a":
            captured = _read(self.services.camera_capture)
            if captured and len(captured) == 2 and _valid_preview(captured[1]):
                self.saved = captured
                self.review = True
                self.notice = ""
            else:
                self.notice = "Capture unavailable"
        elif key == "b":
            if self.saved:
                self.review = not self.review
                self.notice = ""
            else:
                self.notice = "No capture yet"

    def draw(self, c):
        c.header("Test pattern" if self.services.demo else "Optics", "Camera")
        frame = self.saved[1] if self.review and self.saved else _read(self.services.camera_preview)
        ok = _valid_preview(frame)
        c.rect(12, 48, 216, 19, ACCENT)
        c.text(17, 53, "Review" if self.review else "Viewfinder", INK)
        c.right(223, 53, ("%d × %d" % (frame[0], frame[1])) if ok else "Offline", INK)
        x, y, w, h = 12, 70, 216, 119
        c.rect(x, y, w, h, INK)
        if ok:
            sw, sh = frame[:2]
            dw, dh = min(w, h * sw / sh), min(h, w * sh / sw)
            cx, cy = x + (w - dw) / 2, y + (h - dh) / 2
            c.gray(cx, cy, dw, dh, frame)
            if not self.review:
                if self.guide:
                    for n in (1, 2):
                        xp, yp = cx + dw * n / 3, cy + dh * n / 3
                        for j in range(int(cy + 2), int(cy + dh - 1), 4):
                            c.dot(xp, j, ACCENT)
                        for i in range(int(cx + 2), int(cx + dw - 1), 4):
                            c.dot(i, yp, ACCENT)
                # Open center preserves the focused subject.
                c.line(114, 129.5, 118.2, 129.5, ACCENT, 0.7)
                c.line(121.8, 129.5, 126, 129.5, ACCENT, 0.7)
                c.line(120, 123.5, 120, 127.7, ACCENT, 0.7)
                c.line(120, 131.3, 120, 135.5, ACCENT, 0.7)
        else:
            c.grid(x + 3, y + 3, w - 6, h - 6, 10)
            label = "No sensor feed"
            span = c.measure(label, 2)
            c.rect(120 - span / 2 - 6, 116, span + 12, 24, INK)
            c.center(120, 120, label, PAPER, 2)
        if self.notice:
            c.text(12, 199, self.notice, INK)
        elif self.review and self.saved:
            _fit(c, 12, 199, str(self.saved[0]), 216, MUTED, 1)
        else:
            c.text(12, 199, "L/R   Framing guide", MUTED)
            c.right(228, 199, "On" if self.guide else "Off", INK)
        c.footer("A Retake" if self.review else "A Shutter", "B Live" if self.review else "B Review")
