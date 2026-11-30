"""Check the full maximum-size motor, trimmed leads and proposed pads as one enclosing box.
Usage: check-r1.py REPO V4_DOCK_STL V4_CONTACT_MESH_DIR OUTPUT_JSON
"""
import sys,json
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh
from shapely.geometry import box

repo,dock,contacts,dest=map(Path,sys.argv[1:])
board=repo/'hardware/rev-4/MAIN-4in'
spec=json.loads(Path(__file__).with_name('placement-r1.json').read_text())
x,h,d,X,H,D=spec['envelope_rear_x_h_depth_mm']
def solid(path):
    mesh=trimesh.load_mesh(path)
    obj=m.Manifold(m.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
    assert obj.status()==m.Error.NoError
    return obj
def cuboid(a,b):
    return m.Manifold.cube(tuple(v-u for u,v in zip(a,b))).translate(a)
def seated(s):
    return s.rotate((-12,0,0)).translate((0,-5,16))
def distance(a,b):
    assert abs((a^b).volume())<1e-7
    return round(a.min_gap(b,150),3)
def dockbox(extra_lift,sideplay=0):
    return seated(cuboid((-X-sideplay,.80+d,h),(-x+sideplay,.80+D,H+extra_lift)))
metrics={}
v3=repo/'hardware/accessories/desk-charge-dock-v3/mechanical/LAB-40-desk-dock-fit-body-v3.stl'
for label,path in [('V4 dock body',dock),('V3 dock body',v3),('V4 seated leaves',contacts/'leaves-seated.stl'),('V4 free leaves',contacts/'leaves-free.stl'),('V4 contact PCB',contacts/'strip.stl')]:
    reference=solid(path)
    metrics[label]={'seated_gap_mm':distance(dockbox(0),reference),'straight_insertion_gap_with_0.4mm_sideplay_mm':distance(dockbox(180,.4),reference)}
pack=cuboid((x,h-69,d),(X,H-69,D))
for name in ('jauch-contact-base','standard-dunes-lid','adafruit328-contact-base','batteryspace-contact-base','slim-dunes-lid'):
    metrics[name]={'seated_gap_mm':distance(pack,solid(board/'mechanical'/(name+'-r4.stl')))}
boardparts=json.loads((board/'validation/physical-placement-r4.json').read_text())
candidate=box(101-X,192-H,101-x,192-h)
mirrored=box(101+x,192-H,101+X,192-h)
neighbors={}
mirrored_neighbors={}
for r,v in boardparts.items():
    if v['rear']:
        neighbors[r]=round(candidate.distance(box(*v['bounds'])),3)
        mirrored_neighbors[r]=round(mirrored.distance(box(*v['bounds'])),3)
assert min(neighbors.values())>0
report={'kicad_center_xy_mm':[128,178.1],'rear_view_from_left_edge_mm':13,'from_bottom_edge_mm':13.9,
        'outline':spec['envelope_rear_x_h_depth_mm'],'footprint_courtyard_or_extent_clearance_mm':dict(sorted(neighbors.items(),key=lambda kv:kv[1])[:5]),
        'antenna_footprint_clearance_mm':neighbors['ANT401'],'cad_gaps':metrics,
        'mirrored_right_option_board_only_mm':dict(sorted(mirrored_neighbors.items(),key=lambda kv:kv[1])[:6]),
        'scope':'Motor envelope only. Nominal insertion along the board axis plus 0.4 mm lateral float in either direction. Body, both lead paths and lands are bounded together. No routing, tilt, print error, or electrical validation.'}
dest.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
