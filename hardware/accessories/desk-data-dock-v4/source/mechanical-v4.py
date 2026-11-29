"""Build the four-window body from the exact released V3 STL; dimensions in mm."""
from pathlib import Path
import math,json,sys
import manifold3d as m
import trimesh as tm
import numpy as np
root=Path(__file__).resolve().parents[1]; tmp=Path(sys.argv[1]).resolve();tmp.mkdir(parents=True,exist_ok=True)
rows=json.loads((root/'validation/interface-v4.json').read_text())['contacts']
old=tm.load(next((root.parent/'desk-charge-dock-v3/mechanical').glob('*.stl')))
base=m.Manifold(m.Mesh(np.ascontiguousarray(old.vertices,np.float32),np.ascontiguousarray(old.faces,np.uint32)))
assert base.status()==m.Error.NoError
def box(x,d,h,w,t,l):return m.Manifold.cube((w,t,l)).translate((x-w/2,d-t/2,h))
def pose(s):return s.rotate((-12,0,0)).translate((0,-5,16))
def union(solids):return m.Manifold.batch_boolean(solids,m.OpType.Add)
def write(path,solid):
    assert solid.status()==m.Error.NoError
    a=solid.to_mesh64();t=tm.Trimesh(a.vert_properties[:,:3],a.tri_verts,process=True)
    assert t.is_watertight and t.is_volume,path;t.export(path)
# A localized tall tab behind each solder foot retains the V3 outside height and guide geometry.
strip=box(0,-4.3,-9.4,37,1,17.35)
cuts=[]
for v in rows:
    x,h=v['x'],v['tip']
    strip+=box(x,-4.3,6.4,4.3,1,h+6.25-6.4)
    cuts.extend([box(x,-4.38,-23,4.75,1.18,23+h+6.55),box(x,-1.66,.75,3.45,4.65,h+5.9-.75)])
body=base-pose(union(cuts))
assert len(body.decompose())==1 and (body-base).volume()<.001
assert abs(base.bounding_box()[5]-body.bounding_box()[5])<.01
assert (pose(strip)^body).volume()<.002
write(root/'mechanical/LAB-40-desk-data-dock-fit-body-v4.stl',body)
write(tmp/'strip.stl',pose(strip))
def finger(v,free):
    # Simplified 2.5 mm wide leaf, 7 mm long. Closed end uppermost. Probe high and low states.
    x,h=v['x'],v['tip']; d0=-3.8
    height=4.0 if free else 2.94
    path=[(.065,-1.43),(.065,4.85),(.18,5.23),(.48,5.46),(.85,5.49),(1.12,5.32),
          (height-.48,1.01),(height-.13,.45),(height-.075,.18),(height-.07,-.08),(height-.16,-.28),(height-.47,-.40)]
    elements=[]
    for (d1,h1),(d2,h2) in zip(path,path[1:]):
        w=2.5 if d1<=1.12 else 2.05
        elements.append(m.Manifold.batch_hull([box(x,d0+d1,h+h1-.055,w,.12,.11),
                                             box(x,d0+d2,h+h2-.055,w,.12,.11)]))
    return union(elements)
for state,free in [('free',True),('seated',False)]:
    fingers=union([finger(v,free) for v in rows]);assert len(fingers.decompose())==4
    assert (pose(fingers)^body).volume()<.002
    write(tmp/('leaves-'+state+'.stl'),pose(fingers))
def pad(v):
    r=.25
    return m.CrossSection.square((v['width']-2*r,v['height']-2*r),True).offset(r,circular_segments=32).extrude(.055).rotate((90,0,0)).translate((v['x'],-.806,v['h']))
write(tmp/'pads.stl',pose(union([pad(v) for v in rows])))
(root/'validation/mechanical-v4.json').write_text(json.dumps({'body_extent_mm':[round(hi-lo,3) for lo,hi in zip(body.bounding_box()[:3],body.bounding_box()[3:])],
 'removed_volume_mm3':round(base.volume()-body.volume(),2),'body_solids':1,'four_separate_fingers':True,
 'strip_and_fingers_clear_plastic_in_nominal_seated_and_free_models':True,'no_added_plastic_relative_to_v3':True,
 'backstop_height_mm':7.8,'clearance_to_pack_mm':12.2,'contact_aperture_width_mm':3.45,'center_plastic_web_mm':1.65,
 'spring_free_height_mm':4,'spring_nominal_working_height_mm':3,'strip_thickness_mm':1},indent=2)+'\n')
