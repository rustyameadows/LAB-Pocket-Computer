"""CPython screen backend; app code and typography are shared with MicroPython."""
import datetime
import os
import time
from pathlib import Path
from PIL import Image, ImageDraw
from fixture import Fixture
from visual import BLACK, rgb

GRAY565 = [rgb(v, v, v) for v in range(256)]


class Surface:
    """Native RGB565 pixels with the same integer color operations as framebuf."""
    def __init__(self, size=720):
        if size not in (480, 720):
            raise ValueError("Pocket panels are 480 or 720 pixels square")
        self.size = size
        self.buffer = Image.new("I;16", (size, size), BLACK)
        self.pen = ImageDraw.Draw(self.buffer)
        self.pixels = self.buffer.load()
        self.gray_cache = None

    def fill(self, color):
        self.pen.rectangle((0, 0, self.size-1, self.size-1), fill=color)

    def fill_rect(self, x, y, width, height, color):
        if width > 0 and height > 0:
            self.pen.rectangle((x, y, x+width-1, y+height-1), fill=color)

    def pixel(self, x, y, color=None):
        if 0 <= x < self.size and 0 <= y < self.size:
            if color is None:
                return self.pixels[x, y]
            self.pixels[x, y] = color
        return 0

    def packed(self):
        return self.buffer.tobytes("raw", "I;16")

    def gray_rect(self, x, y, width, height, sw, sh, samples):
        key = (width, height, sw, sh)
        if self.gray_cache and self.gray_cache[0] is samples and self.gray_cache[1] == key:
            tile = self.gray_cache[2]
        else:
            columns = [i * sw // width for i in range(width)]
            rows = []
            previous_y = -1
            for out_y in range(height):
                src_y = out_y * sh // height
                if src_y != previous_y:
                    row = samples[src_y * sw : (src_y + 1) * sw]
                    line = bytes(map(row.__getitem__, columns))
                    previous_y = src_y
                rows.append(line)
            gray = Image.frombytes("L", (width, height), b"".join(rows))
            tile = gray.point(GRAY565, mode="I").convert("I;16")
            if isinstance(samples, bytes):
                self.gray_cache = (samples, key, tile)
        self.buffer.paste(tile,(x,y))

    def panel(self, size):
        if size != self.size:
            raise ValueError("Render a new surface for the requested panel")
        return Image.frombytes("RGB", (size, size), self.packed(), "raw", "BGR;16")


class DesktopServices(Fixture):
    def __init__(self, demo=True, folder=None):
        self.origin = time.monotonic_ns()
        super().__init__(demo)
        self.folder = Path(folder) if folder else Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")/"lab-pocket-playground"/"captures"
        self.last_file = None

    def now_ms(self):
        return (time.monotonic_ns()-self.origin)//1000000

    def clock(self):
        return time.localtime()

    def save_image(self, image, prefix):
        self.folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        path = self.folder/(prefix+"-"+stamp+".png")
        with path.open("xb") as stream:
            image.save(stream, format="PNG")
        self.last_file = path
        return path

    def camera_capture(self):
        if self.target is None:
            return None
        w,h,data = self.target
        path = self.save_image(Image.frombytes("L",(w,h),bytes(data)), "test-chart")
        return (path.stem, self.target)
