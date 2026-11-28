"""Device capabilities. The board owns I/O, the apps own their presentation."""
import time
from companion import Companion

class BoardServices:
    demo = False
    weather_demo = False

    def __init__(self, board):
        self.board = board
        self._last = time.ticks_ms()
        self._ms = 0
        self.link = Companion(self.now_ms, writer=getattr(board, "write_companion", None))

    def now_ms(self):
        stamp = time.ticks_ms()
        self._ms += time.ticks_diff(stamp, self._last)
        self._last = stamp
        return self._ms

    def poll(self):
        self.now_ms()
        read = getattr(self.board, "read_companion", None)
        if read:
            try:
                packet = read(512)
                if packet:
                    self.link.feed(packet)
            except OSError:
                self.link.disconnect()
        self.link.tick()

    def clock(self):
        clock = getattr(self.board, "clock", time.localtime)
        return clock()

    def weather(self):
        return self.link.weather

    def battery(self):
        gauge = getattr(self.board, "battery", None)
        return gauge() if gauge else None

    def camera_preview(self):
        camera = getattr(self.board, "camera_preview", None)
        return camera() if camera else None

    def camera_capture(self):
        capture = getattr(self.board, "camera_capture", None)
        return capture() if capture else None
