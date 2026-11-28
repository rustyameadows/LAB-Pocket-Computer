"""Camera marks in the R4 CAD's millimetres. One unit of time is the entire edit."""
import math
import numpy as np

WIDTH, HEIGHT = 1080, 1350
# Start fraction, shot name, then signed yaw/pitch/roll (deg), aim Y, coverage (mm), lens (mm).
SHOTS = (
    (0., 'Left rail approach', (-48,-15,-18,2,194,58), (-20,-9,-5,16,161,58)),
    (2.95/20.8, 'Display sweep into the second seat', (-14,9,-3,36,123,69), (19,-2,5,37,117,69)),
    (4.3/20.8, 'Turn down the right edge', (61,1,13,17,168,60), (34,-17,0,11,157,60)),
    (6.15/20.8, 'From the foot of the device', (-7,-56,-8,0,164,60), (14,-33,2,11,157,60)),
    (8.90/20.8, 'Left shoulder', (-48,6,-19,23,148,66), (-20,1,-2,31,131,66)),
    (11.1/20.8, 'Right rail interruption', (52,-22,15,12,157,63), (23,-13,2,17,142,63)),
    (13.35/20.8, 'Overhead conversation', (-14,7,-3,37,116,75), (16,-2,4,38,117,75)),
    (16.15/20.8, 'Left low return', (-61,-10,-10,11,169,58), (-27,-15,-1,13,159,58)),
    (18.7/20.8, 'Last orbit to whole object', (9,12,1,21,146,66), (41,10,9,1,194,66)),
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
