"""V4 Jauch pack, in millimetres. The rear PCB face is z=0."""
from pathlib import Path
import runpy
import numpy as np

def recipe(previous):
    return runpy.run_path(str(Path(previous)/'relief-r1.py'))

SEAM=10.20
TOP=13.30
EDGE_PEAKS=[
    # x, y, width along x, width along y, prominence
    (-30, 33, 10, 9, .86), (-30, 8, 11, 10, .98), (-29,-19, 10, 11, 1.),
    (-25,-41, 10, 9, .75), (-12,-48, 10, 9, .74), (12,-46, 11, 9, .95),
    (30,-31, 11, 10, 1.), (30,-5, 10, 11, .86), (29,21, 11, 10, 1.),
    (24,42, 11, 8, .78), (10,47, 10, 8, .83), (-15,47, 11, 8, .92),
]

def ease(t):
    t=np.clip(t,0.,1.)
    return t**3*(10.+t*(-15.+6.*t))

def boundary(x,y):
    qx,qy=np.abs(x)-28.1,np.abs(y)-45.4
    a,b=np.maximum(0,qx),np.maximum(0,qy)
    den=np.maximum(np.hypot(a,b),1e-12)
    nx=np.where((a+b)==0,(qx>=qy).astype(float),a/den)*np.sign(x)
    ny=np.where((a+b)==0,(qx<qy).astype(float),b/den)*np.sign(y)
    depth=3.6-np.hypot(a,b)-np.minimum(np.maximum(qx,qy),0)
    return depth,nx,ny

def lobes(x,y):
    field=np.zeros_like(x,dtype=float)
    for cx,cy,rx,ry,amp in EDGE_PEAKS:
        field+=amp*np.exp(-1.18*(((x-cx)/rx)**2+((y-cy)/ry)**2))
    return field

def mount_guard(x,y,min_radius,blend):
    return ease((np.minimum(np.hypot(x,y-44.2),np.hypot(x,y+45.4))-min_radius)/blend)

def camera_fade(x,y):
    # Original on-axis camera pupil is only 5.765 mm past the V4 end wall.
    return ease((np.hypot(x,54.765-y)-12.)/10.)

def crest(kind,x,y,prior):
    field=lobes(x,y)
    rim=(3.85 if kind=='retrofit' else 4.95)*field
    return np.hypot(prior['hills'](x,y),rim)*mount_guard(x,y,3.75,4.2)*camera_fade(x,y)

def offset_at_seam(kind,field):
    return 1.48+1.31*field if kind=='retrofit' else .58+3.25*field

def deform(points,kind,prior,part):
    p=np.array(points,copy=True)
    x,y,z=points.T
    d,nx,ny=boundary(x,y)
    bx,by=x+d*nx,y+d*ny
    field=lobes(bx,by)
    # Actual distance inside V4's rounded exterior. The whole convex shoulder
    # receives the same displacement; its inner fillet and the cell stay fixed.
    u,v=2.4-d,z-(TOP-2.4)
    depth=2.4-np.hypot(np.maximum(u,0),np.maximum(v,0))-np.minimum(np.maximum(u,v),0)
    outer=ease((1.14-depth)/.90)
    side=outer*ease((10.-d)/7.35)
    skin=ease((1.18-d)/.94)
    if kind=='retrofit':
        growth=ease((z-9.8)/.35)
        dz=np.zeros_like(z)
    else:
        growth=ease((z-1.35)/7.0)
        # Move the visible seam and carry the same continuous relief into the lower shell.
        # The registration lip and inside wall are beyond the 1.18 mm exterior band.
        move=ease((z-1.35)/(SEAM-1.35))*(1.-ease((z-SEAM)/(TOP-SEAM)))
        dz=-(.26+2.78*field)*skin*move*mount_guard(x,y,2.70,2.1)
    outward=offset_at_seam(kind,field)*side*growth*mount_guard(x,y,2.52,.92)*camera_fade(bx,by)
    p[:,0]+=outward*nx
    p[:,1]+=outward*ny
    # The rolled shoulder takes the crest progressively as it turns up onto the lid.
    p[:,2]+=dz*camera_fade(bx,by)+crest(kind,x,y,prior)*outer*ease((z-SEAM)/(TOP-SEAM))
    if kind=='matched' and part=='tray':
        # Leave a printable opening at the outside of the joint. The internal
        # bearing stops and the nut pockets retain the V4 locations.
        p[:,2]-=.33*ease((1.60-d)/.82)*ease((z-7.9)/(SEAM-7.9))*mount_guard(x,y,2.56,1.0)
    return p
