"""Mechanical study, all dimensions in mm. Run with Python, manifold3d and trimesh.
Local board axes: x right looking at the keypad, d back, h up from the bottom edge.
Specify a build directory for the fitted spring and board review meshes.
"""
from pathlib import Path
import sys, math, json
import manifold3d as m
import numpy as np
import trimesh as tm

root=Path(__file__).resolve().parents[1]
build=Path(sys.argv[1]);build.mkdir(parents=True,exist_ok=True)
def rounded(w,l,r):
    return m.CrossSection.square((w-2*r,l-2*r),True).offset(r,circular_segments=64)
def block(x,d,h,w,t,ht):
    return m.Manifold.cube((w,t,ht)).translate((x-w/2,d-t/2,h))
def skin(w,l,r,h,x=0,y=0):
    return rounded(w,l,r).extrude(.02).translate((x,y,h))
def hull(a,b):return m.Manifold.batch_hull([a,b])
def union(items):return m.Manifold.batch_boolean(items,m.OpType.Add)
def pose(obj):return obj.rotate((-12,0,0)).translate((0,-5,16))
def hullblock(x,d,h,w,t,x2,d2,h2,w2,t2):
    return hull(block(x,d,h,w,t,.03),block(x2,d2,h2,w2,t2,.03))
def write(path,solid):
    assert solid.status()==m.Error.NoError,path
    a=solid.to_mesh64();mesh=tm.Trimesh(vertices=a.vert_properties[:,:3],faces=a.tri_verts,process=True)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,path
    mesh.export(path)
base=hull(skin(92,70,8,0,y=3),skin(94,72,9,1.1,y=3))
base+=hull(skin(94,72,9,1.1,y=3),skin(94,72,9,6.95,y=3))
base+=hull(skin(94,72,9,6.95,y=3),skin(91,69,7.5,8.25,y=3))
# The front lip bridges the seating pads. Last 2.6 mm taper is a lead-in.
rail=hullblock(0,-5.4,-14,85,8.2,0,-4.2,7.9,83,6)
rail+=hullblock(0,-4.2,7.9,83,6,0,-4.55,10.5,80.7,4.55)
# Remove anything closer than d=-1.20. On a seated 1.6 mm PCB that leaves 0.4 mm play.
rail-=block(0,8.8,-18,92,20,36)
fixed=rail
for s in (-1,1):
    # Edge-on feet carry weight. The middle is open under the two SD mouths and J1.
    fixed+=block(s*31.5,-.1,-14,2.4,3.15,14)
    # Lower return kept outside the PCB contour; upper shoulder guides lateral motion.
    fixed+=hullblock(s*42.75,-2.2,-14,3.9,10,s*42.05,-.9,8.2,3.3,7.8)
    fixed+=hullblock(s*42.05,-.9,8.2,3.3,7.8,s*42.6,-.85,12.1,2.5,6.4)
# Rear ribs ride two measured clear strips; the release has different parts on either side.
for x,width in [(-31.45,1.45),(38.80,1.10)]:
    fixed+=block(x,2.70,-14,width,3.8,23.40)
    fixed+=hullblock(x,2.70,9.38,width,3.8,x,3.02,11.3,width,2.9)
# Front guards over the normally rear-facing SD envelopes reject a flipped board before the contacts.
for x in (-24,24):
    for dx in (-2.8,2.8):
        fixed+=hullblock(x+dx,-2.25,5.0,1.3,2.1,x+dx,-2.4,10.45,1.3,1.5)
body=base+pose(fixed)
# Bottom service access for the upright contact strip and its two leads.
body-=pose(block(0,-4.38,-26,57.5,1.18,34.0))
for x in (-24,24):
    body-=pose(block(x,-1.92,.2,4.65,4.9,8.75))
# Bottom-open wire route, electronics bay, and real through-wall USB aperture in the back.
body-=block(0,8,-.1,7,42,4.1)
body-=block(0,27,-.1,29,17,6.15)
# Rounded connector opening, normal to rear vertical wall.
port=rounded(10.1,4.5,1.15).extrude(8).rotate((-90,0,0)).translate((0,33,4.65))
body-=port
assert len(body.decompose())==1
write(root/'mechanical/LAB-40-desk-dock-fit-body-v1.stl',body)
# Model the two physical spring leaves in uncompressed and seated configurations.
def spring(x,depth):
    # x-extruded side profile; curved beam envelope, not a forming die.
    profile=[(-3.8,1.15),(-3.68,1.02),(-3.55,1.25),(-3.56,6.76),(-3.44,7.22),
             (-3.04,7.58),(-2.65,7.60),(-2.30,7.33),(depth-.24,5.62),(depth,5.18),
             (depth,4.9),(depth-.20,4.65),(depth-.5,4.58),(depth-.7,4.72)]
    # Scale the spring about its mounting plane for the uncompressed review.
    points=[(d,h) for d,h in profile[3:]]
    runs=[]
    for (d1,h1),(d2,h2) in zip(points,points[1:]):
        runs.append(hull(block(x,d1,h1-.08,1.45,.14,.16),block(x,d2,h2-.08,1.45,.14,.16)))
    runs.append(block(x,-3.71,1.15,1.45,.18,5.72))
    return union(runs)
for label,dep in [('seated',-.87),('free',.13)]:
    write(build/('leaves-'+label+'.stl'),pose(union([spring(x,dep) for x in (-24,24)])))
strip=block(0,-4.30,-9.4,57,1,17.35)
write(build/'strip.stl',pose(strip))
grounds=block(-24,-.83,1.75,4,.06,5.5)
plus=block(24,-.83,2.75,4,.06,4.5)
write(build/'pads.stl',pose(grounds+plus))
# Check the solid against swept installed assembly envelopes, with no contact-tip
# preload included. Shell model uses its released 63.4 x 98 mm maximum outline.
checks={}
for name,local in {
 'PCB nominal (sharp corners, conservative)':block(0,0,0,80,1.6,163.765),
 'Jauch / Adafruit shell':block(0,.8+11.3/2,20,63.4,11.3,98),
 '18 mm rear shell envelope':block(0,.8+18/2,20,63.4,18,98),
 'left occupied SD slot':block(-22,2.0,-4,16,2.4,23),
 'right occupied SD slot':block(22,2.0,-4,16,2.4,23),
 'native USB receptacle':block(0,2.35,-.55,13.45,3.10,9.05)}.items():
    swept=hull(local,local.translate((0,0,22)))
    vol=(body^pose(swept)).volume()
    assert abs(vol)<.001,(name,vol)
    checks[name]=round(vol,6)
# Traces in a clearance envelope are evaluated separately from physical fit.
rev=block(24,-2.0,-3.9,14,2.4,21)
reverse={}
for lift in (10,14):
    reverse[str(lift)]=round((body^pose(rev.translate((0,0,lift)))).volume(),3)
assert reverse['10']>0
summary={'dims_mm':[94,72],'deck_top_mm':8.27,'board_bottom_world_z_mm':16,'lean_degrees':12,
         'solid_volume_cm3':round(body.volume()/1000,2),'connected_solids':len(body.decompose()),
         'swept_intersection_mm3':checks,'reversed_SD_envelope_interference_mm3_by_lift_mm':reverse}
(root/'validation/fit-checks-v1.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary))
