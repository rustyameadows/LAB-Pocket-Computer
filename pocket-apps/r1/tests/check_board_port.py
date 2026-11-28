"""Run with MicroPython directly against an extracted source or .mpy archive."""
import gc
import os
import sys
import time
from board_runtime import Device, FrameSamples, PanelRows
from board_port import PocketPort, DebouncedKeys, PhotoFiles


def test_row_bytes():
    for size in (480, 720):
        rows = 3
        source = bytearray(size * 2 * rows)
        for y in range(rows):
            for x in range(size):
                i = (y * size + x) * 2
                source[i] = x % 256
                source[i+1] = 12 + y
        for big in (True, False):
            counter = [17]
            def sink(y, row):
                assert y == counter[0] and len(row) == 2 * size
                for x in range(size):
                    assert row[2*x] == (12+y-17 if big else x % 256)
                    assert row[2*x+1] == (x % 256 if big else 12+y-17)
                counter[0] += 1
            PanelRows(size, sink, big).send(memoryview(source), 17, rows)
            assert counter[0] == 20
    print("Native scanline positions and both RGB565 byte orders verified")


def test_keys():
    raw = [0]
    scan = DebouncedKeys(lambda: raw[0], 5)
    assert scan() == 0
    raw[0] = 1 | 0x80000
    assert scan() == 0
    time.sleep_ms(7)
    assert scan() == 0x80001
    raw[0] = 0x80000
    assert scan() == 0x80001
    time.sleep_ms(7)
    assert scan() == 0x80000


def test_sample_failure():
    class IntermittentCamera:
        def __init__(self):
            self.calls = 0
        def camera_preview(self):
            self.calls += 1
            if self.calls == 1:
                raise OSError("Sensor busy")
            return (1, 1, b"\x7f")
    camera = IntermittentCamera()
    samples = FrameSamples(camera)
    samples.samples = {}
    assert samples.camera_preview() is None and samples.camera_preview() is None
    assert camera.calls == 1
    samples.samples = {}
    assert samples.camera_preview() == (1, 1, b"\x7f") and camera.calls == 2


class UART:
    def __init__(self):
        self.rx = b"x" * 700
        self.tx = b""
    def any(self):
        return len(self.rx)
    def read(self, n):
        result, self.rx = self.rx[:n], self.rx[n:]
        return result
    def write(self, data):
        self.tx += data
        return len(data)


def test_port(photo_directory, size, strip_height):
    a = bytearray(96*64)
    for i in range(len(a)):
        a[i] = i % 256
    camera = lambda: (96, 64, a)
    files = PhotoFiles(camera, photo_directory)
    filename, sample = files()
    assert filename == "PK000001.PGM"
    assert sample[0:2] == (96, 64)
    assert bytes(sample[2]) == bytes(a)
    with open(photo_directory + "/" + filename, "rb") as f:
        assert f.readline() == b"P5\n"
        assert f.readline() == b"96 64\n"
        assert f.readline() == b"255\n"
        assert f.read() == bytes(a)
    a[1] = 95
    assert sample[2][1] == 1
    second, small = PhotoFiles(camera, photo_directory, review_size=(40, 32))()
    assert second == "PK000002.PGM" and small[:2] == (40, 26)
    assert os.stat(photo_directory + "/" + second)[6] == len(a) + len(b"P5\n96 64\n255\n")
    uart = UART()
    readouts = [0]
    def gauge():
        readouts[0] += 1
        return {"percent": 42, "charging": True, "mv": 3640}
    presented = [0]
    def present(pixels, w, h):
        assert (w,h) == (size,size) and len(pixels) == size*size*2
        presented[0] += 1
    def row(y, pixels):
        assert y == presented[0] % size and len(pixels) == size*2
        presented[0] += 1
    port = PocketPort(size, lambda: 0, present=None if strip_height else present,
                      write_row=row if strip_height else None, strip_height=strip_height,
                      uart=uart, battery=gauge, camera_preview=camera, capture_dir=photo_directory)
    assert len(port.read_companion(512)) == 512
    assert len(port.read_companion(512)) == 188
    assert port.read_companion(512) is None
    assert port.write_companion(b"ok") == 2 and uart.tx == b"ok"
    assert port.battery()["history"] == [42]
    assert port.battery()["percent"] == 42 and readouts[0] == 1
    # Release earlier temporary test data before allocating the board's framebuffer.
    gc.collect()
    device = Device(port)
    device.step()
    from suite import CATALOG
    for slug, _, _, _ in CATALOG:
        device.suite.open(slug)
        device.last_draw = None
        device.step()
    assert presented[0] == (len(CATALOG) + 1) * (size if strip_height else 1)
    gc.collect()
    print("All", len(CATALOG), "apps opened from the device package; free heap after final draw:", gc.mem_free())
    print("Keys, UART bounds, gauge cache, collision-safe PGM and review ownership verified")



test_row_bytes()
gc.collect()
test_keys()
test_sample_failure()
test_port(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
