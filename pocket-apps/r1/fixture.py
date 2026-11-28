"""Deterministic, explicitly simulated inputs for the playground and render tests."""
from companion import Companion


class Fixture:
    _target = None
    def __init__(self, demo=True):
        self.ms = 0
        self.demo = demo
        self.weather_demo = demo
        self.link = Companion(self.now_ms, demo=demo)
        self.captures = 0
        self.target = self.make_target() if demo else None

    def now_ms(self):
        return self.ms

    def clock(self):
        t = (9*3600+42*60+18+self.ms//1000) % 86400
        return (2026,11,27,t//3600,t//60%60,t%60,4,331)

    def poll(self):
        self.link.tick()

    def weather(self):
        return self.link.weather

    def battery(self):
        if self.demo:
            return {"percent":78, "mv":3924, "charging":False,
                    "history":[91,91,90,89,89,87,86,86,84,82,82,81,80,80,78]}

    @classmethod
    def make_target(cls):
        if cls._target is None:
            folder = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
            with open(folder + "/assets/optics-target-r1.pgm", "rb") as stream:
                if stream.readline().strip() != b"P5":
                    raise ValueError("Invalid grayscale test chart")
                w, h = [int(v) for v in stream.readline().split()]
                if stream.readline().strip() != b"255":
                    raise ValueError("Expected an 8-bit grayscale chart")
                pixels = stream.read()
                if len(pixels) != w * h:
                    raise ValueError("Incomplete test chart")
            cls._target = (w, h, pixels)
        return cls._target

    def camera_preview(self):
        return self.target

    def camera_capture(self):
        if self.target is not None:
            self.captures += 1
            return ("TEST-%03d" % self.captures, self.target)
