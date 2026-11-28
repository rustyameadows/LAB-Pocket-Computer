"""Configurable MicroPython peripheral bindings for the Pocket Suite."""
import errno
import os
import time
from board_runtime import PanelRows


class DebouncedKeys:
    """Debounce independent bits of a 20-bit pressed-key mask."""
    def __init__(self, read_mask, settle_ms=12):
        self.read_mask = read_mask
        self.settle_ms = settle_ms
        self.previous = 0
        self.stable = 0
        self.changed = [0] * 20

    def __call__(self):
        raw = int(self.read_mask()) & 0xfffff
        now = time.ticks_ms()
        changed = raw ^ self.previous
        pending = raw ^ self.stable
        for i in range(20):
            bit = 1 << i
            if changed & bit:
                self.changed[i] = now
            if pending & bit and time.ticks_diff(now, self.changed[i]) >= self.settle_ms:
                self.stable ^= bit
        self.previous = raw
        return self.stable


class BatterySamples:
    """Cache gauge I/O and keep a bounded, evenly sampled RAM trend."""
    def __init__(self, read, interval_ms=30000):
        self.read = read
        self.interval_ms = interval_ms
        self.last_read = None
        self.last_sample = None
        self.latest = None
        self.history = []

    def __call__(self):
        now = time.ticks_ms()
        if self.last_read is not None and time.ticks_diff(now, self.last_read) < 1000:
            return self.latest
        self.last_read = now
        self.latest = None
        reading = self.read()
        if not reading:
            return None
        pct = reading.get("percent")
        if not isinstance(pct, (int, float)) or not 0 <= pct <= 100:
            return None
        if self.last_sample is None or time.ticks_diff(now, self.last_sample) >= self.interval_ms:
            if len(self.history) >= 90:
                self.history.pop(0)
            self.history.append(int(pct))
            self.last_sample = now
        self.latest = dict(reading)
        if "history" not in self.latest:
            self.latest["history"] = self.history
        return self.latest


def _exists(path):
    try:
        os.stat(path)
        return True
    except OSError as error:
        if error.args[0] == errno.ENOENT:
            return False
        raise


class PhotoFiles:
    """Persist sensor frames as PGM and keep a separate, bounded review image."""
    def __init__(self, preview, directory, review_size=(320, 240)):
        if not directory:
            raise ValueError("Choose a capture directory")
        if len(review_size) != 2 or any(not isinstance(v, int) or v < 1 for v in review_size):
            raise ValueError("Choose positive review width and height")
        self.preview = preview
        self.directory = directory.rstrip("/") or "/"
        self.next_number = 1
        self.review_size = review_size

    def __call__(self):
        frame = self.preview()
        if not frame:
            return None
        w, h, pixels = frame
        if not isinstance(w, int) or not isinstance(h, int) or min(w, h) <= 0 or len(pixels) != w * h:
            raise ValueError("Expected an 8-bit grayscale frame")
        if not _exists(self.directory):
            os.mkdir(self.directory)
        while self.next_number <= 999999:
            name = "PK%06d.PGM" % self.next_number
            self.next_number += 1
            dest = self.directory + "/" + name
            partial = dest + ".part"
            if not _exists(dest) and not _exists(partial):
                break
        else:
            raise OSError("Photo numbering exhausted")
        # Compute review data first; allocation failure must leave storage untouched.
        max_width, max_height = self.review_size
        tw = max(1, min(w, max_width, w * max_height // h))
        th = max(1, min(h, max_height, h * max_width // w))
        thumbnail = bytearray(tw * th)
        for y in range(th):
            row = (y * h // th) * w
            for x in range(tw):
                thumbnail[y * tw + x] = pixels[row + x * w // tw]
        view = memoryview(pixels)
        try:
            with open(partial, "wb") as f:
                header = ("P5\n%d %d\n255\n" % (w, h)).encode()
                if f.write(header) != len(header):
                    raise OSError("Short photo header write")
                for offset in range(0, len(view), 1024):
                    chunk = view[offset:offset + 1024]
                    if f.write(chunk) != len(chunk):
                        raise OSError("Short photo write")
            os.rename(partial, dest)
        except OSError:
            try:
                os.remove(partial)
            except OSError:
                pass
            raise
        return (name, (tw, th, thumbnail))


class PocketPort:
    """Bind the board manufacturer's drivers to a Pocket Suite device."""
    def __init__(self, size, read_keys, write_row=None, present=None, big_endian=False,
                 debounce_ms=12, clock=None, uart=None, battery=None,
                 camera_preview=None, camera_capture=None, capture_dir=None, strip_height=0,
                 review_size=(320, 240)):
        if size not in (480, 720):
            raise ValueError("Choose a 480 or 720 square panel")
        if not callable(read_keys) or (write_row is None) == (present is None):
            raise ValueError("Provide read_keys and exactly one display presenter")
        self.read_keys = DebouncedKeys(read_keys, debounce_ms) if debounce_ms else read_keys
        if strip_height and write_row is None:
            raise ValueError("Strip rendering requires a synchronous write_row callback")
        self.size = size
        self.strip_height = strip_height
        if write_row is not None:
            self.panel_rows = PanelRows(size, write_row, big_endian)
        if present is not None:
            self.present_native_rgb565 = present
        if clock is not None:
            self.clock = clock
        if uart is not None:
            self.uart = uart
            self.read_companion = self._uart_read
            self.write_companion = uart.write
        if battery is not None:
            self.battery = BatterySamples(battery)
        if camera_preview is not None:
            self.camera_preview = camera_preview
        if camera_capture is not None:
            self.camera_capture = camera_capture
        elif camera_preview is not None and capture_dir is not None:
            self.camera_capture = PhotoFiles(camera_preview, capture_dir, review_size)

    def present_native_rgb565(self, pixels, width, height):
        if width != self.size or height != self.size or len(pixels) != width*height*2:
            raise ValueError("Expected a full physical RGB565 panel frame")
        self.panel_rows.send(memoryview(pixels), 0, height)

    def _uart_read(self, limit):
        count = self.uart.any()
        return self.uart.read(min(count, limit)) if count else None
