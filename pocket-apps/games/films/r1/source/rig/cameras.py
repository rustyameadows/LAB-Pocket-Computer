"""Camera marks in the R4 CAD's millimetres. One unit of time is the entire edit."""
import math
import numpy as np

WIDTH, HEIGHT = 1080, 1350
# Start fraction, shot name, then signed yaw/pitch/roll (deg), aim Y, coverage (mm), lens (mm).
SHOTS = (
    (0.00, 'Approach from the left', (-41,-12,-9,1,183,60), (-10,3,-2,6,171,60)),
    (0.16, 'Rainbow close-up', (24,14,5,27,142,72), (-8,3,-1,30,132,72)),
    (0.31, 'Across the color keys', (40,-31,-12,0,163,58), (11,-21,-4,3,162,58)),
    (0.47, 'Look down on the palette', (-10,4,-3,5,170,74), (12,-3,2,4,166,74)),
    (0.66, 'From the lower rail', (-37,-39,14,-1,162,60), (-12,-22,6,3,161,60)),
    (0.79, 'Confirm the swatch', (18,10,8,23,144,68), (-8,1,0,19,150,68)),
    (0.90, 'Reveal the whole Pocket', (-11,-12,-2,6,170,59), (-32,-8,-9,1,184,59)),
)
def cut(i, count):
    starts = [round(start * count) for start, *_ in SHOTS]
    index = max(k for k, start in enumerate(starts) if i >= start)
    end = starts[index + 1] if index + 1 < len(SHOTS) else count
    return index, (i - starts[index]) / max(1, end - starts[index] - 1)

def pose(index, t, overscan=1.):
    start, end = np.array(SHOTS[index][2:4], dtype=float)
    u = .23*t + .77*t*t*(3.-2.*t)
    yaw, pitch, roll, y, span, lens = start*(1.-u) + end*u
    pitch += 2.5 * math.sin(math.pi*u)
    a, b, r = np.radians((yaw, pitch, roll))
    back = np.array([math.sin(a)*math.cos(b), math.sin(b), math.cos(a)*math.cos(b)])
    right = np.cross([0,1,0], back); right /= np.linalg.norm(right)
    up = np.cross(back, right)
    camera = np.eye(4)
    camera[:3, 0] = right*math.cos(r) + up*math.sin(r)
    camera[:3, 1] = -right*math.sin(r) + up*math.cos(r)
    camera[:3, 2] = back
    camera[:3, 3] = np.array([0,y,3]) + back*(span*lens/36.)
    near, far = .32, 1700.
    proj = np.zeros((4,4))
    proj[1,1] = 2*lens/(36*overscan); proj[0,0] = proj[1,1]*HEIGHT/WIDTH
    proj[2,2] = -(far+near)/(far-near); proj[2,3] = -2*near*far/(far-near)
    proj[3,2] = -1.
    return camera, proj, proj @ np.linalg.inv(camera)
