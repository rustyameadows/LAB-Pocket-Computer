"""Reuse the released R4 front casting and its actual TL3301 relief. All geometry is mm."""
import json
import sys
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh

repo, out, log = map(Path, sys.argv[1:4])
host = repo/'hardware/rev-4/main-40-solid-posts-r4'
previous = host/'print/two-piece-dummy-r1/LAB-40-R4-front-dummy-r1.stl'
placement = json.loads((host/'validation/physical-placement-r4.json').read_text())
study = json.loads((host/'studies/keypad-spacing-r3/review/LAB-40-keypad-layout-measurements-r3.json').read_text())
grid = study['minimum_switch_copper_clearance_through_all_positions']['centered6x5']
width, length = 80.0, study['board_height']
face = float(np.float32(.8))
def solid(path):
    mesh = trimesh.load_mesh(path,process=True)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent
    obj = m.Manifold(m.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
    assert obj.status()==m.Error.NoError and len(obj.decompose())==1
    return obj
def box(x,y,z,w,h,d):
    return m.Manifold.cube((w,h,d)).translate((x,y,z))
def peak(obj,x,y):
    return max(hit.position[2] for hit in obj.ray_cast((x,y,12),(x,y,-1)))
def union(parts):
    return m.Manifold.batch_boolean(parts,m.OpType.Add)

original = solid(previous)
old_keys = []
for i in range(1,21):
    x,y=placement[f'SW{i}']['xy']
    old_keys.append((x-61,192-y))
def cluster(x,y,z):
    return box(x-4.5,y-6.4,z,9,12.8,7)
# At this level the raised legend and LED are disconnected from the switch.
cx,cy=old_keys[0]
islands=(original ^ cluster(cx,cy,face+.0005)).decompose()
candidates=[part for part in islands if part.bounding_box()[5]>4]
assert len(candidates)==1
switch=candidates[0]
assert abs(peak(switch,cx,cy)-5.089)<.002 and 130<switch.volume()<145
# Extend the base of the extracted relief into the board by 0.02 mm.
root=switch.slice(face+.001).extrude(.024).translate((0,0,face-.02))
switch=(switch+root).translate((-cx,-cy,0))
blank=original-union([cluster(x,y,face) for x,y in old_keys])
deck=box(-1,-1,face+.002,82,80,7)
assert (blank ^ deck).volume()<.0001, 'old keypad features still present'
first_x,last_x=grid['first_last_switch_center_x']
new_keys=[(float(x),length-y) for y in grid['row_centers_from_pcb_top']
          for x in np.linspace(first_x,last_x,6)]
assert len(new_keys)==30
model=blank+union([switch.translate((x,y,0)) for x,y in new_keys])
assert model.status()==m.Error.NoError and len(model.decompose())==1
def printable_surface(solid):
    # STL stores float32 vertices. Split the triangle opposite any edge that
    # rounds onto its middle vertex, preserving its winding and exact surface.
    raw=solid.to_mesh()
    vertices,inverse=np.unique(raw.vert_properties[:,:3],axis=0,return_inverse=True)
    faces=inverse[raw.tri_verts]
    faces=faces[(faces[:,0]!=faces[:,1]) & (faces[:,0]!=faces[:,2]) & (faces[:,1]!=faces[:,2])]
    while True:
        tri=vertices[faces].astype(float)
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
        collapsed=np.flatnonzero(area==0)
        if not len(collapsed):
            break
        targets={}
        for index in collapsed:
            longest=np.argmax(np.linalg.norm(tri[index]-np.roll(tri[index],-1,axis=0),axis=1))
            a,c,b=map(int,np.roll(faces[index],-longest))
            targets.setdefault((c,a),[]).append((index,b))
        touched=set()
        for k in range(3):
            for neighbor in np.flatnonzero(area>0):
                if neighbor in touched:
                    continue
                c,a=int(faces[neighbor,k]),int(faces[neighbor,(k+1)%3])
                stack=targets.get((c,a))
                if stack:
                    index,b=stack.pop()
                    opposite=int(faces[neighbor,(k+2)%3])
                    faces[index]=[c,b,opposite]
                    faces[neighbor]=[b,a,opposite]
                    touched.add(neighbor)
        if not touched:
            raise ValueError('Unresolved collinear STL edge')
    return vertices,faces
vertices,faces=printable_surface(model)
file=out/'LAB-40-6x5-screen-front-fit-r1.stl'
trimesh.Trimesh(vertices,faces,process=False).export(file)
final=solid(file)
bounds=final.bounding_box()
assert np.allclose(bounds,original.bounding_box(),atol=.001)
glass_zone=box(-1,80,-1,82,85,9)
# Compare both solid differences, including board within the screen/carrier region.
glass_delta=((original-final)^glass_zone).volume()+((final-original)^glass_zone).volume()
assert glass_delta<.0001, glass_delta
envelope=final ^ deck
islands=[ob for ob in envelope.decompose() if ob.volume()>.001]
assert len(islands)==30
tips=[peak(final,x,y) for x,y in new_keys]
assert all(abs(z-5.089)<.002 for z in tips)
assert all(abs(peak(final,x,y+4.17)-face)<.002 for x,y in new_keys)
assert all(abs(peak(final,x,y-4.53)-face)<.002 for x,y in new_keys)
bottom=final.slice(.40); prior_bottom=original.slice(.40)
assert abs((bottom-prior_bottom).area())+abs((prior_bottom-bottom).area())<.0001
report={'mesh':file.name,'size_mm':list(np.round(np.subtract(bounds[3:],bounds[:3]),4)),
        'watertight_single_solid':True,'unchanged_screen_and_carrier_symmetric_difference_mm3':glass_delta,
        'unchanged_flat_seam_at_z_0.4':True,'switch_count':len(islands),
        'centers_xy_from_front_lower_left_mm':np.round(new_keys,4).tolist(),
        'pitch_xy_mm':[round((last_x-first_x)/5,4),13.5], 'actuator_above_board_mm':round(tips[0]-face,3),
        'glass_above_board_mm':round(bounds[5]-face,3), 'facets':len(faces)}
log.write_text(json.dumps(report,indent=2)+'\n')
print(file,report['size_mm'],len(faces),len(islands),round(glass_delta,8))
