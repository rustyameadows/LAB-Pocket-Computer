"""Standard Dunes, two press-in end latches. Coordinates in installed millimetres."""
from pathlib import Path
import argparse
import runpy
import manifold3d as m

# The hook and ridge are offset from the central M1.6 board sleeve.
# Profiles run around the section in (distance from center of pack, height).
SNAP_X = 12.0
WIDTH = 8.0
BEAM_IN = 45.62
BEAM_OUT = 46.72
RIDGE_IN = 46.91
NOSE = 47.27
ROOT_Z = 1.75
RIDGE = [(47.87,5.82), (47.70,5.82), (RIDGE_IN,6.61),
         (RIDGE_IN,6.96), (47.77,7.59), (47.87,7.59)]
SPRING = [(44.85,.84), (47.05,.84), (47.05,1.12),
          (46.82,1.36), (46.74,1.52), (BEAM_OUT,ROOT_Z),
          (BEAM_OUT,6.90), (NOSE,7.45), (NOSE,7.65),
          (46.64,8.45), (45.82,8.45), (BEAM_IN,8.25), (BEAM_IN,ROOT_Z),
          (45.59,1.60), (45.52,1.46), (45.32,1.24), (44.85,1.03)]

def prism(profile, width, sign):
    """Extrude in X, then mirror both end positions about the pack center."""
    section = m.CrossSection([profile])
    if section.is_empty():
        section = m.CrossSection([list(reversed(profile))])
    solid = section.extrude(width).transform(((0,0,1,SNAP_X-width/2),
                                              (1,0,0,0), (0,1,0,0)))
    return solid if sign > 0 else solid.rotate((0,0,180))

def load_tools(repo):
    root = repo/'hardware/rev-4'
    b = runpy.run_path(str(root/'battery-cartridge-r13/source/build-r13.py'))
    host, r7, g = b['setup'](repo)
    return host, r7, g, b

def blank_parts(repo):
    host, _, g, b = load_tools(repo)
    load, rr, cyl = g['load'], g['rr'], b['cyl']
    # Start from the uninterrupted Dunes wall, before the R13 cross-screw cuts.
    lid = load(host/'mechanical/standard-dunes-lid-r4.stl')
    base = load(host/'mechanical/adafruit328-contact-base-r4.stl')
    for locations, height in ((g['mounts'],9.31), (g['closures'](False),10.11)):
        inside = rr(0,0,60.15,94.90,1.64,height-1.64,1.30)
        for x,y in locations:
            lid -= inside ^ cyl(x,y,1.63,height+.01,2.64)
    for x,y in g['closures'](False):
        base += cyl(x,y,.05,1.01,2.07)
        base -= cyl(x,y,1.01,2.57,2.59) ^ rr(0,0,60.70,95,1.01,1.60,2.40)
    for x,y in g['mounts']:
        sleeve = cyl(x,y,2.53,9.27,2.53) ^ rr(0,0,59.70,94.40,2.47,6.85,1.30)
        base += sleeve - cyl(x,y,2.40,9.41,.99)
    return lid, base

def build(repo, out):
    lid, base = blank_parts(repo)
    _, _, _, b = load_tools(repo)
    for sign in (-1, 1):
        base += prism(SPRING, WIDTH, sign)
        lid += prism(RIDGE, WIDTH+1.4, sign)
    b['save'](lid, out/'mechanical/standard-dunes-snap-lid-r14.stl')
    b['save'](base, out/'mechanical/standard-snap-base-r14.stl')

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repo',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    build(args.repo,args.out)
