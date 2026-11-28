"""Add the populated expansion circuit to the separate-carrier assembly and render the rear top edge.
Run in Blender on the corresponding installed R6 scene, passing the component-only KiCad GLB.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector

here=Path(__file__).resolve().parents[1]
s=bpy.context.scene
size=s['panel_code']
panel=json.loads((here.parent/'s31-r5/source/panel-envelopes-r5.json').read_text())[size]
top=192-panel['board_height']
mid=(top+192)/2
assembly=bpy.data.objects['LAB Pocket assembly']
native=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
added=set(bpy.data.objects)-native
meshes={o:o.matrix_world.copy() for o in added if o.type=='MESH'}
names={ref:[] for ref in ('J801','U801','C801','C802')}
collection=bpy.data.collections.new('08 · Breadboard expansion');s.collection.children.link(collection)
transform=Matrix.Translation((-101,mid,0))
for obj,world in meshes.items():
    p=obj
    while p and p.name not in names:p=p.parent
    ref=p.name if p else obj.name.split('_')[0]
    if ref not in names:raise ValueError(obj.name)
    names[ref].append(obj.name)
    for c in list(obj.users_collection):c.objects.unlink(obj)
    collection.objects.link(obj);obj.parent=assembly;obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.matrix_basis=transform@world
for obj in added:
    if obj.type!='MESH':bpy.data.objects.remove(obj,do_unlink=True)
assert all(names.values()),names
# Check the real connector STEP mesh at its native KiCad XY and negative (rear) Z.
socket=[o for o in collection.objects if o.name in names['J801']]
points=[o.matrix_basis@Vector(v) for o in socket for v in o.bound_box]
print('J801 bounds',[(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)],flush=True)
assert abs((max(p.x for p in points)+min(p.x for p in points))/2-24)<.1
assert abs(min(p.z for p in points)+2.9)<.4
text=bpy.data.curves.new('Expansion pin legend','FONT')
text.body='3V3  47-40  GND';text.size=1.05;text.align_x='CENTER';text.align_y='CENTER'
label=bpy.data.objects.new('Rear GPIO pin legend',text);collection.objects.link(label)
label.parent=assembly;label.location=(24,mid-(top+10.5),-.05);label.rotation_euler.y=math.pi
text.materials.append(bpy.data.materials['Ivory silkscreen'])
folder=here/'blender';folder.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/f'LAB-S31-{size}-top-port-r7.blend'),compress=True)
# Observe the connector mouth from outside the top edge.
assembly.rotation_euler.y=math.pi
bpy.data.objects['Studio floor'].location.z=-s['carrier_face_z']-.07
camera=s.camera;aim=Vector((-10,mid-top-12,1.9));back=Vector((-.16,.76,1.32)).normalized()
right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right).normalized()
camera.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
camera.location=aim+back*160;camera.data.type='ORTHO';camera.data.ortho_scale=66;camera.data.dof.use_dof=False
s.render.resolution_x,s.render.resolution_y=1024,650;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=6;s.cycles.samples=24;s.cycles.use_denoising=True
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
s.render.filepath=str(here/'review'/f'LAB-S31-{size}-rear-top-detail-r7.jpg')
bpy.ops.render.render(write_still=True)
