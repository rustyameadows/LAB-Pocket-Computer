"""Exercise proportional type, native raster sizes, and per-pixel RGB565 coverage."""
from desktop import Surface
from visual import ACCENT, INK, PAPER, Canvas


def run(size):
    surface = Surface(size)
    c = Canvas(surface, size)
    assert c.measure('WWW') > 1.8*c.measure('iii')
    assert abs(c.measure('0187', 4)-c.measure('9999', 4)) < .1
    assert c.measure('W', 2, True) > c.measure('i', 2, True)
    c.fill(PAPER)
    c.text(10, 10, 'Case', INK, 2)
    lower = surface.packed()
    c.fill(PAPER)
    c.text(10, 10, 'CASE', INK, 2)
    assert lower != surface.packed()
    # Render the same glyph over each ink independently, then across their seam.
    surfaces = []
    for base in (PAPER, ACCENT, None):
        c.fill(PAPER if base is None else base)
        if base is None:
            c.rect(34,0,206,240,ACCENT)
        c.text(10,12,'S',INK,6)
        surfaces.append(surface.panel(size))
    left, right, both = surfaces
    seam = 34*c.scale
    assert both.crop((0,0,seam,size)).tobytes() == left.crop((0,0,seam,size)).tobytes()
    assert both.crop((seam,0,size,size)).tobytes() == right.crop((seam,0,size,size)).tobytes()
    assert len(both.crop((0,0,60*c.scale,70*c.scale)).getcolors(512)) >= 20
    return both


if __name__ == '__main__':
    a, b = run(480), run(720)
    from PIL import Image
    assert b.tobytes() != a.resize((720,720), Image.Resampling.NEAREST).tobytes()
    print('Native regular/bold type, tabular digits, mixed case, and split-color edge coverage passed.')
