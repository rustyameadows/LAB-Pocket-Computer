"""Sweep the Triple Reed profile down both ends and both long walls of the R7 cartridge.
Arguments are the repository rev-4 directory, R12 output directory and scratch directory.
"""
from pathlib import Path
import json
import runpy
import sys

import manifold3d as md
import numpy as np

PITCH = 2.
RISE = 1.26
SIDE_RISE = .90
ROLL = 2.4
W, L = 63.4, 98.
PLAN_R = 3.6
LAND = 1.65
START = LAND + .50
FEET_Y = (44.2,-45.4)


def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


def profile(q):
    unit=(q/PITCH+.5)%1-.5
    return np.sqrt(np.maximum(0,1-4*unit**2))


def foot_runout(x,y):
    gain=np.ones_like(x)
    for yy in FEET_Y:
        gap=np.hypot(np.maximum(abs(x)-1.5,0), y-yy)-1.5
        gain*=ease((gap-.13)/1.05)
    return gain


def rolled_skin(z):
    # Construct the flat crown and the rolled walls as a single parametric surface.
    # The same perimeter indices and normals carry each bead over the full quarter turn.
    cx,cy=W/2-PLAN_R,L/2-PLAN_R
    flat_r=PLAN_R-ROLL
    steps=-np.cos(np.linspace(0,np.pi,33))
    interior=np.unique(np.concatenate([steps+i for i in range(-28,29)]))
    interior=interior[abs(interior)<cx]
    corner_x=cx+flat_r*np.sin(np.linspace(0,np.pi/2,90))
    xs=np.unique(np.r_[-corner_x[::-1],interior,corner_x])
    dx=np.maximum(abs(xs)-cx,0)
    dy=np.sqrt(np.maximum(0,flat_r**2-dx**2))
    dy[[0,-1]]=0  # eliminate endpoint sqrt roundoff
    y_end=cy+dy
    edge=np.linspace(0,.20,65)
    u=np.r_[edge,.5,1-edge[::-1]]
    xx=np.broadcast_to(xs[:,None],(len(xs),len(u)))
    yy=y_end[:,None]*(2*u-1)
    flat=np.stack((xx,yy,np.full(xx.shape,z)),axis=-1).reshape(-1,3)
    grid=np.arange(len(flat)).reshape(xx.shape)
    a,b,c,d=[p.ravel() for p in (grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:])]
    patches=[np.stack((a,b,c),axis=-1),np.stack((a,c,d),axis=-1)]
    # Perimeter runs counterclockwise viewed from outside the pack.
    lip=np.r_[grid[:,0],grid[-1,1:],grid[-2::-1,-1],grid[0,-2:0:-1]]
    xy=flat[lip,:2]
    radial=xy-np.clip(xy,[-cx,-cy],[cx,cy])
    normal=radial/np.linalg.norm(radial,axis=1)[:,None]
    surface_gain=profile(flat[:,0])*foot_runout(flat[:,0],flat[:,1])
    outer=[flat+np.stack((np.zeros(len(flat)),np.zeros(len(flat)),
                          RISE*surface_gain-.035*(1-surface_gain)),axis=-1)]
    inner=[flat-[0,0,.32]]
    # Conserve pitch measured on the rolled surface. End-wall ribs descend vertically.
    # On the long sides the next reed appears as the surface turns around the edge.
    bottom_shoulder=z-ROLL
    corner_steps=np.linspace(0,np.pi/2,76)[1:]
    wall_steps=np.linspace(bottom_shoulder,START,int(np.ceil((bottom_shoulder-START)/.055))+1)[1:]
    sections=[(angle,0.) for angle in corner_steps]+[(np.pi/2,bottom_shoulder-zz) for zz in wall_steps]
    previous=lip
    count=len(flat)
    for angle,descent in sections:
        along=ROLL*angle+descent
        xy_ring=xy+normal*(ROLL*np.sin(angle))
        zr=bottom_shoulder+ROLL*np.cos(angle)-descent
        unit=np.column_stack((normal*np.sin(angle),np.full(len(xy),np.cos(angle))))
        pos=np.column_stack((xy_ring,np.full(len(xy),zr)))
        bead=profile(xy[:,0]+normal[:,0]*along)
        # Full relief on the face. On the walls the crown falls to 0.90 mm to keep the grip slim.
        relief=SIDE_RISE+(RISE-SIDE_RISE)*np.cos(angle)**2
        gain=bead*ease((zr-START)/.9)*foot_runout(xy_ring[:,0],xy_ring[:,1])
        outer.append(pos+unit*(relief*gain-.035*(1-gain))[:,None])
        inner.append(pos-.32*unit)
        current=np.arange(count,count+len(xy))
        count+=len(xy)
        nxt=np.roll(previous,-1)
        nx2=np.roll(current,-1)
        patches.extend((np.stack((previous,current,nx2),axis=-1),np.stack((previous,nx2,nxt),axis=-1)))
        previous=current
    surf=np.vstack(patches)
    nxt=np.roll(previous,-1)
    close=np.vstack((np.stack((previous,previous+count,nxt+count),axis=-1),
                     np.stack((previous,nxt+count,nxt),axis=-1)))
    faces=np.vstack((surf,surf[:,::-1]+count,close))
    shape=md.Manifold(md.Mesh(np.float32(np.vstack([*outer,*inner])),np.uint32(faces)))
    assert shape.status()==md.Error.NoError, shape.status()
    return shape.simplify(.0014)


def footprint(solid,origin,axis):
    s=np.array(origin,dtype=float);end=s+np.array(axis)*12
    hits=solid.ray_cast(s,end)
    return np.dot(np.array(hits[0].position)-s,np.array(axis)) if hits else None


def verify(out,rev4):
    old=runpy.run_path(str(rev4/'battery-cartridge-r7/source/geometry-r7.py'))
    report={}
    for size,z in [('standard',11.30),('slim',9.55)]:
        shell=old['load'](out/'mechanical'/f'LAB-40-{size}-triple-reed-shell-r12.stl')
        s={}
        for label,side,sign in [('upper end','y',1),('lower end','y',-1),('right long side','x',1),('left long side','x',-1)]:
            if side=='y':
                # Probe peaks and valleys 1.55 mm above the bottom-plate seam.
                readings=[60-footprint(shell,(xx,sign*60,LAND+1.55),(0,-sign,0))-L/2 for xx in (8,9,10,11,12)]
            else:
                readings=[]
                for depth in np.linspace(START+.93,z-ROLL-.01,111):
                    # Probe horizontal crests running down the middle of the long rail.
                    readings.append(42-footprint(shell,(sign*42,0,depth),(-sign,0,0))-W/2)
            amplitude=max(readings)-min(readings)
            assert amplitude>.71,(size,label,amplitude)
            seam=(60-footprint(shell,(8,sign*60,1.99),(0,-sign,0))-L/2 if side=='y'
                  else 42-footprint(shell,(sign*42,0,1.99),(-sign,0,0))-W/2)
            assert abs(seam)<.012,(size,label,seam)
            s[label]=dict(measured_wall_rib_relief_mm=round(float(amplitude),3),wall_offset_at_z_1_99_mm=round(float(seam),4))
        bounds=np.asarray(shell.bounding_box()).reshape(2,3)
        s['maximum_installed_xy_mm']=np.ptp(bounds,axis=0)[:2].round(2).tolist()
        report[size]=s
    (out/'validation'/'edge-probes-r12.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    rev4,out,scratch=(Path(a).resolve() for a in sys.argv[1:])
    common=runpy.run_path(str(Path(__file__).with_name('build-shell-r12.py')))
    common['build'](rev4,out,scratch,rolled_skin)
    verify(out,rev4)
