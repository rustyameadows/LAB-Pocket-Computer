"""Generate both native-size Pocket type assets using Pillow and FreeType.

Usage: python3 dev/build_type.py [path-to-dejavu-ttf-directory]
"""
import struct
import zlib
import sys
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/usr/share/fonts/truetype/dejavu')
DEST = Path(__file__).resolve().parents[1] / 'type'
EXTRA = '°×↑↓→←·–−±÷…—éèàüöäÉçêñ’“”‘Øø✓↗'
CHARS = ''.join(chr(n) for n in range(32, 127)) + EXTRA
# Small labels need a slightly bigger em for readability. Large values stay light.
FACES = [(size, bold) for size in range(1, 9) for bold in (False, True)]
RECORD = struct.Struct('<IHBBbhH')


def build(panel):
    factor = panel / 240
    index = bytearray()
    with (DEST / ('sans%d.a4' % panel)).open('wb') as data:
        for size, bold in FACES:
            em = (10.2 if size == 1 else 10.0) * size * factor
            face = 'DejaVuSansCondensed' + ('-Bold' if bold else '') + '.ttf'
            font = ImageFont.truetype(str(FONT_DIR / face), round(em))
            cap = -font.getbbox('H', anchor='ls')[1]
            for ch in CHARS:
                x0, y0, x1, y1 = font.getbbox(ch, anchor='ls')
                w, h = x1 - x0, y1 - y0
                run_bytes = bytearray()
                if w and h:
                    im = Image.new('L', (w, h))
                    ImageDraw.Draw(im).text((-x0, -y0), ch, fill=255, font=font, anchor='ls', stroke_width=0)
                    alpha = bytes((v+8)//17 for v in im.tobytes())
                    for row in range(h):
                        runs = bytearray()
                        for value, group in groupby(alpha[row*w:(row+1)*w]):
                            count = sum(1 for _ in group)
                            while count > 0:
                                span = min(count, 16)
                                runs.append((value << 4) + span-1)
                                count -= span
                        run_bytes.append(len(runs))
                        run_bytes.extend(runs)
                packed = zlib.compress(run_bytes, 9, wbits=10) if run_bytes else b''
                index.extend(RECORD.pack(data.tell(), len(packed), w, h, x0, y0+cap,
                                         round(font.getlength(ch)*16)))
                data.write(packed)
    (DEST / ('sans%d.idx' % panel)).write_bytes(index)
    print(panel, len(index), (DEST / ('sans%d.a4' % panel)).stat().st_size)


if __name__ == '__main__':
    DEST.mkdir(exist_ok=True)
    for panel in (480, 720):
        build(panel)
