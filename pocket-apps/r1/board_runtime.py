"""Render Pocket applications directly into a 480/720 native MicroPython surface."""
import time
import framebuf
import gc


class PanelRows:
    """Synchronous transport for physical RGB565 scanlines, with optional byte swap."""
    def __init__(self, size, write_row, big_endian=False):
        self.size = size
        self.write_row = write_row
        self.swap = bytearray(size * 2) if big_endian else None

    def send(self, view, first_y, count):
        pitch = self.size * 2
        for y in range(count):
            row = view[y*pitch:(y+1)*pitch]
            if self.swap is not None:
                for i in range(0, pitch, 2):
                    self.swap[i], self.swap[i+1] = row[i+1], row[i]
                row = self.swap
            self.write_row(first_y+y, row)


class StripSurface:
    """Expose native panel coordinates over a clipped, reusable band of scanlines."""
    def __init__(self, buffer, size, rows):
        self.fb = framebuf.FrameBuffer(buffer, size, rows, framebuf.RGB565)
        self.clip_y0 = 0
        self.clip_y1 = rows

    def fill(self, color):
        self.fb.fill(color)

    def fill_rect(self, x, y, w, h, color):
        if y < self.clip_y1 and y+h > self.clip_y0:
            self.fb.fill_rect(x, y-self.clip_y0, w, h, color)

    def pixel(self, x, y, color=None):
        if self.clip_y0 <= y < self.clip_y1:
            if color is None:
                return self.fb.pixel(x, y-self.clip_y0)
            self.fb.pixel(x, y-self.clip_y0, color)

    def hline(self, x, y, w, color):
        if self.clip_y0 <= y < self.clip_y1:
            self.fb.hline(x, y-self.clip_y0, w, color)

    def vline(self, x, y, h, color):
        self.fill_rect(x, y, 1, h, color)

    def line(self, x1, y1, x2, y2, color):
        if min(y1,y2) < self.clip_y1 and max(y1,y2) >= self.clip_y0:
            self.fb.line(x1, y1-self.clip_y0, x2, y2-self.clip_y0, color)


class FrameSamples:
    """Read each sensor once per physical refresh, even when rendering in bands."""
    def __init__(self, services):
        self.base = services
        self.samples = None

    def __getattr__(self, name):
        return getattr(self.base, name)

    def _sample(self, name):
        values = self.samples
        if values is None:
            return getattr(self.base, name)()
        if name not in values:
            try:
                values[name] = getattr(self.base, name)()
            except (OSError, ValueError, RuntimeError):
                if name == "now_ms":
                    raise
                values[name] = None
        return values[name]

    def clock(self):
        return self._sample("clock")

    def now_ms(self):
        return self._sample("now_ms")

    def weather(self):
        return self._sample("weather")

    def battery(self):
        return self._sample("battery")

    def camera_preview(self):
        return self._sample("camera_preview")


class Device:
    def __init__(self, board, services=None):
        self.board = board
        size = board.size
        if size not in (480, 720):
            raise ValueError("Select a 480 or 720 square panel")
        strip_height = getattr(board, "strip_height", 0)
        if strip_height and (not isinstance(strip_height, int) or not 1 <= strip_height < size):
            raise ValueError("Strip height must be between one and panel height minus one")
        # Reserve the largest contiguous allocation before loading the fonts and apps.
        height = strip_height or size
        gc.collect()
        self._buffer = bytearray(size * height * 2)
        self._view = memoryview(self._buffer)
        self.strip_height = strip_height
        self.size = size
        self.pixels = None if strip_height else self._buffer
        if strip_height:
            self.surface = StripSurface(self._buffer, size, height)
        else:
            self.surface = framebuf.FrameBuffer(self._buffer, size, size, framebuf.RGB565)
        from visual import Canvas
        from services import BoardServices
        from suite import PocketSuite
        self.canvas = Canvas(self.surface, size=size)
        base = services if services is not None else BoardServices(board)
        self.services = FrameSamples(base) if strip_height else base
        self.suite = PocketSuite(self.services)
        self.last_draw = None

    def draw(self):
        if not self.strip_height:
            self.suite.draw(self.canvas)
            self.board.present_native_rgb565(self._buffer, self.size, self.size)
            return
        self.services.samples = {}
        try:
            for y in range(0, self.size, self.strip_height):
                count = min(self.strip_height, self.size-y)
                self.surface.clip_y0, self.surface.clip_y1 = y, y+count
                self.suite.draw(self.canvas)
                self.board.panel_rows.send(self._view, y, count)
        finally:
            self.services.samples = None

    def step(self):
        mask = self.board.read_keys()
        changed = self.suite.mask != mask
        self.suite.sample_keys(mask)
        self.suite.update()
        now = self.services.now_ms()
        interval = 33 if self.suite.active in ("snake", "pong", "camera", "timer") else 200
        if self.last_draw is None or changed or now - self.last_draw >= interval:
            self.draw()
            self.last_draw = now


def run(board):
    device = Device(board)
    while True:
        device.step()
        time.sleep_ms(5)
