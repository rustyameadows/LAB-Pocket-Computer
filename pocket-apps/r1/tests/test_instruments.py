"""Control and layout checks for Pocket instrument screens."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from instruments import Battery, Camera, Clock, Weather
from visual import INK


class Screen:
    """Record app layout in design units. Native pixel parity runs separately."""
    def __init__(self):
        self.strings = []
        self.images = []

    def text(self, x, y, value, color=INK, size=1, bold=False):
        self.strings.append(str(value))
        assert 0 <= x < 240 and 0 <= y < 240

    def right(self, x, y, value, color=INK, size=1):
        self.text(x - self.measure(value, size), y, value, color, size)

    def center(self, x, y, value, color=INK, size=1):
        self.text(x - self.measure(value, size) / 2, y, value, color, size)

    def measure(self, value, size=1, bold=False):
        return len(str(value)) * 5.5 * size

    def header(self, section, title):
        self.strings.extend((section, title))

    def footer(self, left, right=""):
        self.strings.extend((left, right))

    def rect(self, x, y, width, height, color):
        assert 0 <= x <= x + width <= 240 and 0 <= y <= y + height <= 240

    box = rect

    def line(self, x, y, ex, ey, color, width=1):
        assert min(x, ex, y, ey) >= 0 and max(x, ex, y, ey) < 240 and width > 0

    def disc(self, x, y, radius, color):
        self.rect(x - radius, y - radius, radius * 2, radius * 2, color)

    def circle(self, x, y, radius, color, width):
        self.disc(x, y, radius, color)

    def dot(self, x, y, color):
        self.line(x, y, x, y, color)

    def grid(self, x, y, w, h, step):
        self.rect(x, y, w, h, INK)

    def gray(self, x, y, w, h, frame):
        self.rect(x, y, w, h, INK)
        self.images.append((x, y, w, h, frame))


class Fixture:
    demo = True
    weather_demo = True
    offline = False
    shutter_error = False
    def clock(self):
        return None if self.offline else (2026,11,27,23,59,59,4,331)

    def battery(self):
        return None if self.offline else {"percent":97, "mv":4190, "charging":False, "history":[100,98,97]}

    def weather(self):
        return None if self.offline else {"temp_c":-100, "condition":"Snow", "place":"STATION",
                                             "humidity":93.42, "updated":"23:55",
                                             "forecast":[("DAY " + str(i),-10,-3) for i in range(6)]}

    def camera_preview(self):
        return None if self.offline else (16,16,bytes(range(256)))

    def camera_capture(self):
        if self.shutter_error:
            raise OSError("Camera busy")
        return None if self.offline else ("SHOT-01", self.camera_preview())


class InstrumentTests(unittest.TestCase):
    def setUp(self):
        self.services = Fixture()

    def render(self, app):
        screen = Screen()
        app.draw(screen)
        return screen.strings

    def test_clock_modes_and_date(self):
        app = Clock(self.services)
        self.assertIn("23:59", self.render(app))
        app.input("a")
        self.assertIn("11:59", self.render(app))
        app.input("right")
        self.assertIn("PM", self.render(app))
        app.input("right")
        self.assertIn("23", self.render(app))
        app.input("right")
        self.assertEqual(app.face, 0)

    def test_weather_units_and_scrolling(self):
        app = Weather(self.services)
        self.assertIn("-100", self.render(app))
        app.input("a")
        self.assertIn("-148", self.render(app))
        app.input("right")
        for _ in range(10):
            app.input("down")
        rows = self.render(app)
        self.assertEqual(app.first, 2)
        self.assertIn("DAY 5", rows)
        self.assertIn("Updated 23:55", rows)
        self.services.weather_demo = False
        self.assertIn("Atmosphere", self.render(app))

    def test_gauge_and_history_axes(self):
        app = Battery(self.services)
        self.assertIn("4.190 V", self.render(app))
        app.input("right")
        details = self.render(app)
        self.assertIn("90%", details)
        self.assertIn("100%", details)
        self.assertIn("97%", details)
        self.assertIn("Latest", details)

    def test_camera_shutter_review_and_failure(self):
        app = Camera(self.services)
        self.assertIn("Viewfinder", self.render(app))
        app.input("right")
        self.assertIn("On", self.render(app))
        app.input("a")
        self.assertIn("SHOT-01", self.render(app))
        app.input("b")
        self.assertFalse(app.review)
        self.services.shutter_error = True
        app.input("a")
        self.assertIn("Capture unavailable", self.render(app))
        app.input("b")
        self.assertIn("SHOT-01", self.render(app))

    def test_missing_hardware(self):
        self.services.offline = True
        for cls, label in ((Clock,"RTC offline"),(Weather,"No weather"),(Battery,"No telemetry"),(Camera,"No sensor feed")):
            self.assertIn(label, self.render(cls(self.services)))


    def test_camera_fits_native_sensor_frame(self):
        sensor = (640, 350, bytes(640 * 350))
        self.services.camera_preview = lambda: sensor
        screen = Screen()
        Camera(self.services).draw(screen)
        x, y, w, h, image = screen.images[0]
        self.assertIs(image, sensor)
        self.assertAlmostEqual(w / h, 640 / 350)
        self.assertAlmostEqual(w, 216)
        self.assertAlmostEqual(x + w / 2, 120)
