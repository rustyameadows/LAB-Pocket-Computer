"""Capture full, native RGB565 buffers from the Unix MicroPython port."""
import gc
import sys
import framebuf
from visual import Canvas
from scenes import scene, SCENES


def capture(size, folder):
    buf = bytearray(size * size * 2)
    fb = framebuf.FrameBuffer(buf, size, size, framebuf.RGB565)
    canvas = Canvas(fb, size)
    for name in SCENES:
        instance = scene(name)
        instance.draw(canvas)
        with open("%s/%s-%d.raw" % (folder, name, size), "wb") as file:
            file.write(buf)
        del instance
        gc.collect()

for size in (480, 720):
    capture(size, sys.argv[1])
    gc.collect()
print(len(SCENES)*2, "native device frames rendered")
