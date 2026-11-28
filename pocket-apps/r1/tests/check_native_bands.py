"""Hash native frame output to compare full and banded devices in separate heaps."""
import gc
import sys
import hashlib
import binascii
from board_runtime import Device
from board_port import PocketPort
from companion import Companion


class FixedServices:
    demo = True
    weather_demo = True
    def __init__(self):
        self.link = Companion(self.now_ms, demo=True)
        self.preview_calls = 0
        self.gray = bytearray(64*54)
        for i in range(len(self.gray)):
            self.gray[i] = i*13 % 256

    def clock(self):
        return (2026, 11, 27, 17, 12, 43, 4, 331)

    def now_ms(self):
        return 34102

    def poll(self):
        pass

    def battery(self):
        return {"percent": 79, "charging": True, "mv": 3874, "history":[61,70,79]}

    def weather(self):
        return self.link.weather

    def camera_preview(self):
        self.preview_calls += 1
        return (64,54,self.gray)

    def camera_capture(self):
        return None


def compare_scenes(size, band):
    service = FixedServices()
    record = [None,0]
    def full(pixels, width, height):
        assert width == height == size
        record[0].update(pixels)
        record[1] += width*height*2
    def row(y, pixels):
        assert y == record[1] // (size*2)
        record[0].update(pixels)
        record[1] += len(pixels)
    port = PocketPort(size=size, read_keys=lambda: 0, present=None if band else full,
                      write_row=row if band else None, strip_height=band)
    gc.collect()
    device = Device(port, service)
    from suite import CATALOG
    for slug in ["home"] + [s[0] for s in CATALOG] + ["dial", "day-strip", "forecast", "charge-trend"]:
        if slug in ("dial", "day-strip"):
            device.suite.open("clock")
            state = device.suite.apps["clock"]
            state.face = 1 if slug == "dial" else 2
        elif slug == "charge-trend":
            device.suite.open("battery")
            device.suite.press("right")
        elif slug == "forecast":
            device.suite.open("weather")
            device.suite.press("right")
        else:
            device.suite.open(slug)
        if slug == "camera":
            service.preview_calls = 0
        record[0], record[1] = hashlib.sha256(), 0
        device.draw()
        assert record[1] == size*size*2
        if slug == "camera":
            assert service.preview_calls == 1
        print(slug, binascii.hexlify(record[0].digest()).decode())
    gc.collect()
    print("heap_free", gc.mem_free())


compare_scenes(int(sys.argv[1]), int(sys.argv[2]))
