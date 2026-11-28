"""Exterior height above the V4 Jauch lid in millimetres, in the pack's XY frame."""
import numpy as np

MOUNTS = ((0, 44.2), (0, -45.4))
TOP = 13.30
OUTER_SKIN = 12.15  # The V4 cavity ceiling lies below this plane.

def ease(t):
    t = np.clip(t, 0., 1.)
    return t**3 * (10. + t * (-15. + 6.*t))

def gate(x, y):
    # Signed distance to the rounded 63.4 x 98 mm pack outline.
    qx, qy = np.abs(x)-28.1, np.abs(y)-45.4
    inset = 3.6 - np.hypot(np.maximum(qx,0), np.maximum(qy,0)) - np.minimum(np.maximum(qx,qy),0)
    weight = ease(inset/7.8)
    for mx, my in MOUNTS:
        weight *= ease((np.hypot(x-mx,y-my)-4.2)/5.6)
    return weight

def hills(x, y):
    # Offset clusters with a few shared shoulders along the diagonals.
    peaks = [
        (-19, 31, 9.4, 8.2, -.52, 2.6), (1, 29, 12.2, 8.3, .49, 3.5),
        (21, 34, 8.6, 8.1, -.20, 2.7), (17, 10, 11.9, 9.0, .78, 3.7),
        (-12, 11, 11.8, 9.3, -.67, 3.05), (-21,-10, 9.6, 7.9, .18, 3.1),
        (1,-10, 10.1, 8.8, -.60, 3.6), (21,-16, 8.8, 10.7, -.44, 3.15),
        (-13,-34, 12.1, 8.6, .52, 3.5), (11,-36, 10.2, 7.6, -.39, 2.8),
    ]
    z = np.zeros_like(x, dtype=float)
    for cx,cy,rx,ry,angle,amp in peaks:
        dx,dy=x-cx,y-cy
        co,si=np.cos(angle),np.sin(angle)
        u,v=(co*dx+si*dy)/rx,(-si*dx+co*dy)/ry
        z += amp*np.exp(-1.28*(u*u+v*v))
    return z

def dunes(x, y):
    # Curving ridges bend together, then spread apart near their ends.
    u = y + .42*x + 4.8*np.sin((x+4)/12.5 + y/49.) + 1.6*np.sin(x/7.5-y/21.)
    phase = 2*np.pi*u/25.8
    ridge = (.5+.5*np.cos(phase))**1.52
    amplitude = 1.94 + .56*np.cos(x/14.2-y/16.8) + .35*np.sin(x/15.5+y/17.5)
    return .29 + amplitude*ridge

def height(kind, x, y):
    return gate(x,y)*{'hills':hills, 'dunes':dunes}[kind](x,y)
