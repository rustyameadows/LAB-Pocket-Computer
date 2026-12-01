"""Bottom-up Dunes cartridge. All working coordinates are installed millimeters."""
from pathlib import Path
import argparse
import json
import math
import runpy
import manifold3d as m
import numpy as np
import trimesh

M=m.Manifold
# End screw travels toward the cell. Slots accept a hex nut from above.
END_X=17.
AXIS_Z=4.8
FACE=48.91
NUT_OUTER=46.55
NUT_INNER=NUT_OUTER-1.30
BORE_STOP=44.24
LUG_END=47.42
LUG_START=43.70
LUG_TOP=7.10

def volume(s):
    return abs(s.volume())

def box(x,y,w,l,z,Z):
    return M.cube((w,l,Z-z)).translate((x-w/2,y-l/2,z))

def cyl(x,y,z,Z,r,R=None):
    return M.cylinder(Z-z,r,r if R is None else R,80).translate((x,y,z))

def side(obj,sign):
    # Local positive Z points from the center out through the short end.
    return obj.rotate((-90*sign,0,0)).translate((-sign*END_X,0,AXIS_Z))

def place(part,sign,slim):
    # The long protected cell occupies the lower end bay. Bring that closure in
    # through the right wall, forward of the terminal PCB, on the slim version.
    if slim and sign<0:
        return part.rotate((0,0,90)).translate((-17.22,-41.,0))
    return part

def axial(lo,hi,r,R=None):
    return cyl(0,0,lo,hi,r,R)

def nut_gauge(sign,af=3.2,t=1.3,dz=0):
    shape=M.cylinder(t,af/math.sqrt(3),af/math.sqrt(3),6).rotate((0,0,30))
    return side(shape.translate((0,0,NUT_OUTER-t)),sign).translate((0,0,dz))

def screw_gauge(sign,length=4.,r=1.50):
    top=FACE+r-1.50
    neck=top-r+.80
    return side(axial(top-length,neck,.80)+axial(neck,top,.80,r),sign)

def cross_bore(sign):
    return side(axial(BORE_STOP,49.8,.98),sign)

def counter(sign):
    return side(axial(FACE-.52,FACE+0.8,.98,2.30),sign)

def lug(sign):
    x=-sign*END_X
    # Long cross-section spreads the load into the floor. Vertical cheeks stay
    # continuous around the 3.2 mm hex nut and stop it turning.
    bottom=box(x,sign*(LUG_START+LUG_END)/2,8.2,LUG_END-LUG_START,.72,1.03)
    shoulder=box(x,sign*(LUG_START+LUG_END)/2,6.9,LUG_END-LUG_START,2.55,2.56)
    upright=box(x,sign*(LUG_START+LUG_END)/2,6.9,LUG_END-LUG_START,2.54,LUG_TOP)
    blank=M.batch_hull([bottom,shoulder])+upright
    # Slot walls run parallel to the nut flats. A shallow V sets the bore's height.
    gauge=nut_gauge(sign,3.40,1.55).translate((0,sign*.10,.20/math.sqrt(3)))
    slot=M.batch_hull([gauge,gauge.translate((0,0,5))])
    return blank-slot-cross_bore(sign)

def setup(repo):
    root=repo/'hardware/rev-4'
    r7=root/'battery-cartridge-r7'
    g=runpy.run_path(str(r7/'source/geometry-r7.py'))
    return root/'main-40-solid-posts-r4',r7,g

def save(obj,path):
    assert obj.status()==m.Error.NoError and len(obj.decompose())==1,path
    geometry=obj.simplify(.00002).to_mesh()
    verts,remap=np.unique(geometry.vert_properties[:,:3],axis=0,return_inverse=True)
    faces=remap[geometry.tri_verts]
    valid=(faces[:,0]!=faces[:,1]) & (faces[:,0]!=faces[:,2]) & (faces[:,1]!=faces[:,2])
    mesh=trimesh.Trimesh(verts,faces[valid],process=False)
    mesh.export(path)
    check=trimesh.load_mesh(path,process=True)
    assert check.is_volume and check.is_winding_consistent and check.is_watertight,path

def build(repo,out):
    host,r7,g=setup(repo)
    load,rr=g['load'],g['rr']
    parts=out/'mechanical'
    for size in ('standard','slim'):
        slim=size=='slim'
        roof=8.36 if slim else 10.11
        bearing=roof-.80
        old=load(host/f'mechanical/{size}-dunes-lid-r4.stl')
        shell=old
        for locations,z in ((g['mounts'],bearing),(g['closures'](slim),roof)):
            for x,y in locations:
                # The original clear cavity is the hard limit for material removal.
                interior=rr(0,0,60.15,94.90,1.64,z-1.64,1.3)
                shell-=interior ^ cyl(x,y,1.63,z+.01,2.64)
        for sign in (-1,1):
            shell+=place(side(axial(47.62,48.35,2.40),sign),sign,slim)
            shell-=place(cross_bore(sign)+counter(sign),sign,slim)
        save(shell,parts/f'{size}-dunes-lid-r13.stl')
        for kind in (('batteryspace',) if slim else ('adafruit328','jauch')):
            base=load(host/f'mechanical/{kind}-contact-base-r4.stl')
            for x,y in g['closures'](slim):
                base+=cyl(x,y,.05,1.01,2.07)
                interior=rr(0,0,60.70,95.,1.01,1.6,2.4)
                base-=cyl(x,y,1.01,2.57,2.59)^interior
            for x,y in g['mounts']:
                wall=cyl(x,y,2.53,bearing-.04,2.53)
                # The post clears the curved inner rim on all four faces.
                wall=wall ^ rr(0,0,59.70,94.40,2.47,bearing-2.46,1.3)
                if slim:
                    # A full round sleeve would enter the long cell. The outward
                    # half is adequate to carry clamp load and prints vertically.
                    wall-=box(x,y-np.sign(y)*4.5,9,9,2.46,bearing+.02)
                base+=wall-cyl(x,y,2.4,bearing+.1,.99)
            for sign in (-1,1):
                base+=place(lug(sign),sign,slim)
            save(base,parts/f'{kind}-contact-base-r13.stl')
            print(kind,'base /',size,'lid',flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repo',type=Path);ap.add_argument('out',type=Path)
    args=ap.parse_args();build(args.repo,args.out)
