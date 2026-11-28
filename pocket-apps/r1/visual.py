"""Native RGB565 typography and drawing primitives for the 480/720 Pocket panels.

Coordinates are expressed on a 240-unit layout grid. Both text rasterization and
edge coverage use the physical panel's pixels. Surface clipping is read on each
primitive so a board can replay a frame into a moving band.
"""
import math
import struct
try:
    from zlib import decompress as _unpack_mask
except ImportError:
    from deflate import DeflateIO, ZLIB
    from io import BytesIO

    def _unpack_mask(data):
        with DeflateIO(BytesIO(data), ZLIB, 10) as stream:
            return stream.read()


def rgb(r, g, b):
    return ((r & 248) << 8) | ((g & 252) << 3) | (b >> 3)


SIZE = 240
PAPER = rgb(245, 245, 238)
INK = rgb(25, 29, 25)
ACCENT = rgb(225, 255, 18)
MUTED = rgb(81, 88, 78)
RULE = rgb(194, 199, 187)
BLACK, WHITE, LIME = INK, PAPER, ACCENT
DIM = rgb(160, 169, 155)
GRID = rgb(62, 72, 61)
_EXTRA = '°×↑↓→←·–−±÷…—éèàüöäÉçêñ’“”‘Øø✓↗'
_COUNT = 95 + len(_EXTRA)
_RECORD = 13
_TYPE_DIR = (__file__.rsplit('/', 1)[0] + '/' if '/' in __file__ else '') + 'type/'


class _Type:
    """Seekable A4 glyphs. Index pages and recently used masks have bounded RAM."""
    def __init__(self, panel):
        stem = _TYPE_DIR + 'sans%d' % panel
        self.index = open(stem + '.idx', 'rb')
        self.data = open(stem + '.a4', 'rb')
        self.pages = {}
        self.pages_order = []
        self.masks = {}
        self.order = []
        self.used = 0

    def page(self, size, bold):
        face = (max(1, min(8, int(size)))-1)*2 + int(bool(bold))
        page = self.pages.get(face)
        if page is None:
            self.index.seek(face * _COUNT * _RECORD)
            page = self.index.read(_COUNT * _RECORD)
            if len(self.pages_order) == 3:
                del self.pages[self.pages_order.pop(0)]
            self.pages[face] = page
            self.pages_order.append(face)
        return page

    def glyph(self, offset, length):
        mask = self.masks.get(offset)
        if mask is None:
            self.data.seek(offset)
            mask = _unpack_mask(self.data.read(length))
            length = len(mask)
            while self.order and self.used + length > 24576:
                self.used -= len(self.masks.pop(self.order.pop(0)))
            self.used += length
            self.masks[offset] = mask
            self.order.append(offset)
        return mask


def _slot(ch):
    n = ord(ch)
    if 32 <= n <= 126:
        return (n-32)*_RECORD
    n = _EXTRA.find(ch)
    return (n+95 if n >= 0 else 31)*_RECORD


def _blend(fg, bg, a):
    b = 15-a
    return (((((fg >> 11)*a + (bg >> 11)*b + 7)//15) << 11) |
            (((((fg >> 5)&63)*a + ((bg >> 5)&63)*b + 7)//15) << 5) |
            (((fg&31)*a + (bg&31)*b + 7)//15))


_FONTS = {}


class Canvas:
    def __init__(self, surface, size=480):
        if size not in (480, 720):
            raise ValueError('Pocket panel must be 480 or 720 pixels square')
        self.surface = surface
        self.size = size
        self.scale = size//SIZE
        if size not in _FONTS:
            _FONTS[size] = _Type(size)
        self.type = _FONTS[size]
        self.fill = surface.fill
        self._palettes = {}

    def _fade(self, x, y, fg, a):
        if a <= 0:
            return
        if a >= 15:
            self.surface.pixel(x, y, fg)
            return
        bg = self.surface.pixel(x, y)
        key = (fg, bg)
        ramp = self._palettes.get(key)
        if ramp is None:
            if len(self._palettes) >= 64:
                self._palettes.clear()
            ramp = tuple(_blend(fg, bg, i) for i in range(16))
            self._palettes[key] = ramp
        self.surface.pixel(x, y, ramp[a])

    def rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        n = self.scale
        ix, iy = round(x*n), round(y*n)
        left = max(0, ix)
        top = max(getattr(self.surface, 'clip_y0', 0), iy)
        # A sub-unit hairline can straddle two rounding midpoints. Preserve
        # a native pixel so a half-unit divider is visible on either profile.
        right = min(self.size, max(ix+1, round((x+w)*n)))
        bottom = min(getattr(self.surface, 'clip_y1', self.size), max(iy+1, round((y+h)*n)))
        if right > left and bottom > top:
            self.surface.fill_rect(left, top, right-left, bottom-top, color)

    def dot(self, x, y, color):
        self.rect(x, y, 1, 1, color)

    def box(self, x, y, w, h, color, width=.5):
        self.rect(x, y, w, width, color)
        self.rect(x, y+h-width, w, width, color)
        self.rect(x, y+width, width, h-2*width, color)
        self.rect(x+w-width, y+width, width, h-2*width, color)

    def line(self, x, y, ex, ey, color, width=1):
        if x == ex:
            self.rect(x-width/2, min(y, ey), width, max(width, abs(y-ey)), color)
            return
        if y == ey:
            self.rect(min(x, ex), y-width/2, max(width, abs(x-ex)), width, color)
            return
        n = self.scale
        x, y, ex, ey = x*n, y*n, ex*n, ey*n
        dx, dy = ex-x, ey-y
        low = getattr(self.surface, 'clip_y0', 0)
        high = getattr(self.surface, 'clip_y1', self.size)
        r = width*n/2
        # Use horizontal intersections of the stroke rather than testing every
        # pixel inside the segment's bounding rectangle.
        if max(y, ey)+r+1 < low or min(y, ey)-r-1 >= high:
            return
        length2 = dx*dx + dy*dy
        for iy in range(max(low, math.floor(min(y,ey)-r-1)), min(high, math.ceil(max(y,ey)+r+1))):
            t0 = min(1, max(0, (iy-y-r-1)/dy))
            t1 = min(1, max(0, (iy-y+r+1)/dy))
            xa, xb = x+t0*dx, x+t1*dx
            for ix in range(max(0, math.floor(min(xa,xb)-r-1)), min(self.size, math.ceil(max(xa,xb)+r+1))):
                t = min(1, max(0, ((ix+.5-x)*dx + (iy+.5-y)*dy)/length2))
                ox, oy = ix+.5-(x+t*dx), iy+.5-(y+t*dy)
                d = math.sqrt(ox*ox+oy*oy)
                self._fade(ix, iy, color, round(15*(r+.5-d)))

    def _round(self, cx, cy, outer, inner, color):
        n = self.scale
        cx, cy, outer, inner = cx*n, cy*n, outer*n, inner*n
        low, high = getattr(self.surface, 'clip_y0', 0), getattr(self.surface, 'clip_y1', self.size)
        for iy in range(max(low, math.floor(cy-outer-.5)), min(high, math.ceil(cy+outer+.5))):
            dy2 = (iy+.5-cy)**2
            half = math.sqrt(max(0, (outer+.5)**2 - dy2))
            left, right = max(0, math.floor(cx-half)), min(self.size, math.ceil(cx+half))
            solid_outer = math.sqrt(max(0, max(0, outer-.5)**2-dy2))
            solid_inner = math.sqrt(max(0, (inner+.5)**2-dy2)) if inner else 0
            middle = math.sqrt(max(0, max(0, inner-.5)**2-dy2)) if inner else 0
            spans = ((left, min(right, math.ceil(cx-middle-.5))), (max(left, math.floor(cx+middle-.5)), right)) if middle >= .5 else ((left, right),)
            for a, b in spans:
                ix = a
                while ix < b:
                    dx = abs(ix+.5-cx)
                    if dx <= solid_outer and dx >= solid_inner:
                        bound = cx-solid_inner if inner and ix+.5 < cx and solid_inner else cx+solid_outer
                        stop = min(b, max(ix+1, math.floor(bound+.5)))
                        self.surface.fill_rect(ix,iy,stop-ix,1,color)
                        ix = stop
                    else:
                        d = math.sqrt(dx*dx+dy2)
                        cover = min(outer+.5-d, d-inner+.5) if inner else outer+.5-d
                        self._fade(ix, iy, color, round(15*cover))
                        ix += 1

    def circle(self, cx, cy, r, color, width=1):
        self._round(cx, cy, r+width/2, max(0, r-width/2), color)

    def disc(self, cx, cy, r, color):
        self._round(cx, cy, r, 0, color)

    def measure(self, value, size=1, bold=False):
        page = self.type.page(size, bold)
        width16 = 0
        for ch in str(value):
            p = _slot(ch)+11
            width16 += page[p] + page[p+1]*256
        return width16 / (16*self.scale)

    def text(self, x, y, value, color=INK, size=1, bold=False):
        n = self.scale
        origin = round(y*n)
        low = getattr(self.surface, 'clip_y0', 0)
        high = getattr(self.surface, 'clip_y1', self.size)
        if origin - 6*n*size >= high or origin + 14*n*size <= low:
            return
        page = self.type.page(size, bold)
        pen = round(x*n*16)
        for ch in str(value):
            off, length, w, h, dx, dy, adv = struct.unpack_from('<IHBBbhH', page, _slot(ch))
            gx, gy = (pen+8)//16+dx, origin+dy
            pen += adv
            if not length or gx+w <= 0 or gx >= self.size or gy+h <= low or gy >= high:
                continue
            mask = self.type.glyph(off, length)
            p = 0
            for iy in range(gy, min(gy+h,high)):
                end = p+1+mask[p]
                p += 1
                if iy >= low:
                    ix = gx
                    while p < end:
                        run = mask[p]
                        p += 1
                        a, count = run >> 4, (run & 15)+1
                        start, stop = max(0,ix), min(self.size,ix+count)
                        if a == 15 and stop > start:
                            self.surface.fill_rect(start, iy, stop-start, 1, color)
                        elif a:
                            for px in range(start, stop):
                                self._fade(px, iy, color, a)
                        ix += count
                p = end

    def right(self, x, y, value, color=INK, size=1, bold=False):
        self.text(x-self.measure(value,size,bold), y, value, color,size,bold)

    def center(self, x, y, value, color=INK, size=1, bold=False):
        self.text(x-self.measure(value,size,bold)/2, y, value, color,size,bold)

    def grid(self, x, y, w, h, step=8, color=RULE):
        low = getattr(self.surface, 'clip_y0', 0)/self.scale
        high = getattr(self.surface, 'clip_y1', self.size)/self.scale
        for iy in range(int(y),int(y+h),step):
            if iy+1 > low and iy < high:
                for ix in range(int(x),int(x+w),step):
                    self.rect(ix,iy,.65,.65,color)

    def gray(self, x, y, w, h, frame):
        sw, sh, samples = frame
        if sw <= 0 or sh <= 0 or w <= 0 or h <= 0 or len(samples) < sw*sh:
            return
        n = self.scale
        left, top, width, height = round(x*n), round(y*n), round(w*n), round(h*n)
        if width <= 0 or height <= 0:
            return
        native = getattr(self.surface, 'gray_rect', None)
        if native:
            native(left, top, width, height, sw, sh, samples)
            return
        low, high = getattr(self.surface, 'clip_y0', 0), getattr(self.surface, 'clip_y1', self.size)
        # One span for each contiguous run of identical samples on a source
        # scanline. The buffer can be a small sensor thumbnail or a native frame.
        for sy in range(max(0,(low-top)*sh//height), min(sh, (max(0,high-top)*sh+height-1)//height)):
            y0 = max(low, top+(sy*height+sh-1)//sh)
            y1 = min(high, top+((sy+1)*height+sh-1)//sh)
            if y0 >= y1:
                continue
            sx = 0
            while sx < sw:
                start = sx
                v = samples[sy*sw+sx]
                sx += 1
                while sx < sw and samples[sy*sw+sx] == v:
                    sx += 1
                x0 = max(0,left+(start*width+sw-1)//sw)
                x1 = min(self.size,left+(sx*width+sw-1)//sw)
                if x1>x0:
                    self.surface.fill_rect(x0,y0,x1-x0,y1-y0,rgb(v,v,v))

    def header(self, section, title):
        self.fill(PAPER)
        self.rect(12, 7, 5, 6.5, ACCENT)
        self.text(20, 7, section, MUTED)
        self.text(11.5, 19, title, INK, 2, True)
        self.rect(12, 40, 216, .5, RULE)

    def footer(self, left, right=''):
        self.rect(0,218,240,22,PAPER)
        self.rect(12,218,216,.5,RULE)
        if right and self.measure(left)+self.measure(right)>208:
            self.text(12,220,left,INK)
            self.right(228,230,right,MUTED)
        else:
            self.text(12,225,left,INK)
            self.right(228,225,right,MUTED)
