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
names={ref:[] for ref in ('J801','J802','U801','U802','C801','C802','C803','C804')}
collection=bpy.data.collections.new('08 · Dual breadboard expansion');s.collection.children.link(collection)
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
for ref,offset,letter in [('J801',24,'A'),('J802',-24,'B')]:
    socket=[o for o in collection.objects if o.name in names[ref]]
    points=[o.matrix_basis@Vector(v) for o in socket for v in o.bound_box]
    assert abs((max(p.x for p in points)+min(p.x for p in points))/2-offset)<.1
    assert abs(min(p.z for p in points)+2.9)<.4
    for title,x,y,height in [(letter,offset+(-9 if letter=='A' else 9),2.65,1.4),
                             ('G',offset-5.7,7.45,.8),('3V3',offset+5.3,7.45,.8)]:
        text=bpy.data.curves.new('Port '+letter+' marking','FONT')
        text.body=title;text.size=height*1.38;text.align_x='CENTER';text.align_y='CENTER'
        label=bpy.data.objects.new(letter+' · '+title,text);collection.objects.link(label)
        label.parent=assembly;label.location=(x,mid-(top+y),-.11);label.rotation_euler.y=math.pi
        text.materials.append(bpy.data.materials['Ivory silkscreen'])
folder=here/'blender';folder.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
assembly.rotation_euler.y=math.pi
bpy.data.objects['Studio floor'].location.z=-s['carrier_face_z']-.07
camera=s.camera
camera.data.type='ORTHO';camera.data.dof.use_dof=False
s.render.threads_mode='FIXED';s.render.threads=8
s.cycles.samples=48;s.cycles.adaptive_threshold=.025;s.cycles.use_denoising=True
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
for shot,aim,eye,scale,res in [
    ('rear',Vector((0,0,2)),Vector((-.12,-.24,1.65)),180,(820,1250)),
    ('rear-top-detail',Vector((0,mid-top-10,2)),Vector((.06,1.05,1.4)),84,(1280,600))]:
    back=eye.normalized();right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right).normalized()
    camera.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
    camera.location=aim+back*250;camera.data.ortho_scale=scale
    s.render.resolution_x,s.render.resolution_y=res;s.render.resolution_percentage=100
    s.render.filepath=str(here/'review'/f'LAB-S31-{size}-{shot}-r8.jpg')
    if shot=='rear':
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/f'LAB-S31-{size}-dual-rear-ports-r8.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
