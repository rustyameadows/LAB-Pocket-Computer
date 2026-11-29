"""V2 rigid backplate, guide, identical charger lands, upright strip. Units are millimeters."""
import json
import math
import sys
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh as tm

root=Path(__file__).resolve().parents[1]
build=Path(sys.argv[1]);build.mkdir(parents=True,exist_ok=True)
data=json.loads((root/'validation/board-interface-v2.json').read_text())
angle=12
cs=math.cos(math.radians(angle));sn=math.sin(math.radians(angle))
def block(x,d,h,w,t,height):
    return m.Manifold.cube((w,t,height)).translate((x-w/2,d-t/2,h))
def rounded(w,l,r):
    return m.CrossSection.square((w-2*r,l-2*r),True).offset(r,circular_segments=48)
def union(items):return m.Manifold.batch_boolean(items,m.OpType.Add)
def hull(a,b):return m.Manifold.batch_hull([a,b])
def layer(x,d,h,w,t,r):
    return rounded(w,t,r).extrude(.02).translate((x,d,h))
def loft(levels):
    sections=[layer(*v) for v in levels]
    return union([hull(a,b) for a,b in zip(sections,sections[1:])])
def pose(part):
    return part.rotate((-angle,0,0)).translate((0,-5,16))
def swept(local,lift=85):
    # Straight *vertical* in the room; translates toward the keypad in board axes.
    return hull(local,local.translate((0,-sn*lift,cs*lift)))
def write(path,solid):
    assert solid.status()==m.Error.NoError,path
    a=solid.to_mesh64()
    mesh=tm.Trimesh(vertices=a.vert_properties[:,:3],faces=a.tri_verts,process=True)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,path
    mesh.export(path)
base=loft([(0,3,0,92,70,8),(0,3,1.2,94,72,9),(0,3,6.5,94,72,9),(0,3,8.25,91,69,7.8)])
# Full-width web, a rounded top, and an unbroken rear wall behind the battery bay.
# Depth makes the shoulders continuous gussets extending directly into the plinth.
plate=loft([(0,9.4,-15,88,30,4),(0,10.0,0,88,29,4),
            (0,12.0,17,88,25.8,3),(0,12.55,43,87.3,25.2,3),
            (0,12.65,47,85.9,24.8,3.6),(0,12.70,49,82.8,23.8,4.2)])
# Flush rear bearing plane on unoccupied FR-4; cut the receiver wider than the PCB edges here.
plate-=block(0,-19.2,-30,95,40,115)
# One open relief per rear footprint, including the entire vertical insertion sweep.
# 0.40 mm lateral margin; at least 0.5 mm normal margin to conservative package depths.
rear_cuts=[]; actuals={}
for item in data['rear']:
    x0,x1,h0,h1=[item[k] for k in ('x0','x1','h0','h1')]
    x=(x0+x1)/2; w=x1-x0;ht=h1-h0; depth=item['depth']; ref=item['ref']
    actuals[ref]=block(x,.8+depth/2,h0,w,depth,ht)
    # Extend cutter through the nominal face to avoid retaining knife edges under parts.
    extra=1.25 if ref=='ANT401' else .40
    back=.8+depth+.65
    rear_cuts.append(swept(block(x,(back-3)/2,h0-extra,w+2*extra,back+3,ht+2*extra)))
# Pocket reserves the full clear width and depth of an 18 mm shell inside a moulded backplate.
rear_cuts.append(swept(block(0,8.4,19.2,65.0,22.8,99.6)))
plate-=union(rear_cuts)
# Remove all very fine direct-bearing islands by limiting where the plate can meet FR-4.
# Two broad upper shoulders, plus a broad crosswise bearing belt below the battery.
# Continuous material beneath the reliefs carries them into the same backplate.
bearing_windows=union([block(0,.8,-1,77,3,20.2),
                       block(-36.2,.8,11.2,7.6,3,38.5),
                       block(36.2,.8,11.2,7.6,3,38.5)])
plate-=block(0,.6,-15,90,2.8,67)-bearing_windows
front=loft([(0,-5.1,-14,87,10.5,3),(0,-4.9,3.4,85.6,8.4,2.5),
            (0,-5.20,8.4,83,6.3,2.2),(0,-5.6,9.8,79.3,5.4,1.9)])
board_clear=block(0,0,-.40,80.8,2.3,170)
front-=swept(board_clear)
# Edge-on bottom stops and rounded side guides. They locate the PCB laterally.
feet=[]
for side in (-1,1):
    feet.append(block(side*31.6,-.05,-13.5,2.5,3.0,13.5))
    cheek=loft([(side*42.0,-.1,-13.5,4.9,16,2.0),
                (side*42.0,1.5,10,4.3,12.2,1.7),(side*42.4,2,19.0,3.6,10.6,1.5),
                (side*42.6,2,20.5,2.8,9.5,1.1)])
    feet.append(cheek-swept(board_clear))
body=base+pose(union([plate,front,*feet]))
# Sprung contacts and underside service apertures at the new column pitch.
strip_d=-4.62
body-=pose(block(0,strip_d,-26,37.5,1.24,34.8))
for p in data['targets']:
    body-=pose(block(p['x'],-2.5,.0,4.6,5.6,9.60))
body-=block(0,8,-.10,7,42,4.1)
body-=block(0,27,-.10,29,17,6.15)
port=rounded(10.1,4.5,1.15).extrude(8).rotate((-90,0,0)).translate((0,33,4.65))
body-=port
assert len(body.decompose())==1
write(root/'mechanical/LAB-40-desk-dock-fit-body-v2.stl',body)
# Check a 0.025 mm thick band at the actual seated rear PCB face; exclude outside-board material.
# This yields available *nominal projected area*, not a prediction of pressure distribution.
def area_of_bearing(z0,z1):
    slice_box=block(0,.8126,z0,79.2,.025,z1-z0)
    return round((plate^slice_box).volume()/.025,1)
support=area_of_bearing(.1,48.9)
assert support>140
bearing_section=(plate^block(0,.813,.1,79.2,.035,48.8)).rotate((-90,0,0)).slice(-.8126)
patches=[poly.tolist() for poly in bearing_section.to_polygons()]
(root/'validation/rear-bearing-map-v2.json').write_text(json.dumps(patches)+'\n')
# Verify all courtyard/depth envelopes, board, projecting cards and tested battery depths.
vols={}
def check(name,obj):
    v=(body^pose(swept(obj))).volume()
    assert abs(v)<.001,(name,v)
    vols[name]=round(v,5)
check('Bare PCB',block(0,0,0,80,1.6,163.765))
for ref,env in actuals.items():check('Rear / '+ref,env)
for name,depth in [('Jauch',11.3),('Adafruit 328',11.3),('Future envelope',18)]:
    check(name,block(0,.8+depth/2,20,63.4,depth,98))
for s in [-1,1]:check('Populated SD and projection '+str(s),block(s*22,2.0,-4,16,2.4,23))
# Lower front switch hardware starts at h=10 mm; include modeled actuation and solder land body.
for col in range(-2,3):
    check('Front key '+str(18+col),block(col*13.5,-3.1,10,6,4.6,11.2))
def spring(x,shift,free):
    # Analogue of the S1791 closed bend, upright, with a nominal 0.66 mm seated deflection.
    mount=strip_d+.5
    apex=mount+(4 if free else 3.32)
    profile=[(mount+.08,1.17),(mount+.08,6.80),(mount+.22,7.27),(mount+.59,7.61),
             (mount+.99,7.61),(apex-.77,7.1),(apex-.20,5.65),(apex,5.16),
             (apex,4.97),(apex-.23,4.7),(apex-.48,4.66)]
    runs=[]
    for (d1,h1),(d2,h2) in zip(profile,profile[1:]):
        runs.append(hull(block(x,d1,h1+shift-.08,1.45,.13,.16),
                         block(x,d2,h2+shift-.08,1.45,.13,.16)))
    return union(runs)
for label,free in [('free',True),('seated',False)]:
    write(build/('leaves-'+label+'.stl'),pose(union([spring(-13.5,.60,free),spring(13.5,0,free)])))
write(build/'strip.stl',pose(block(0,strip_d,-9.4,36.8,1,18.0)))
# X,H profile -> copper normal on keypad face. Same polygon for each net.
pads=[]
for p in data['targets']:
    pads.append(rounded(p['w'],p['height'],p['r']).extrude(.055).rotate((90,0,0)).translate((p['x'],-.806,p['h'])))
write(build/'pads.stl',pose(union(pads)))
summary={'backplate_width_mm':88,'backplate_height_above_seat_mm':49,
         'width_depth_of_base_mm':[94,72],'angle_from_vertical_deg':angle,
         'trajectory':'vertical translation with board at seated 12 degree viewing angle',
         'sweep_checked_mm':85,'rear_bearing_area_nominal_mm2':support,
         'rear_bearing_area_below_shell_mm2':area_of_bearing(.1,19.2),
         'rear_bearing_area_above_shell_bottom_mm2':area_of_bearing(20,48.9),
         'connected_solids':len(body.decompose()),'solid_volume_cm3':round(body.volume()/1000,2),
         'swept_volume_intersections_mm3':vols}
(root/'validation/fit-checks-v2.json').write_text(json.dumps(summary,indent=2)+'\n')
print('bearing area',support,'below shell',summary['rear_bearing_area_below_shell_mm2'], 'envelopes',len(vols))
