"""Photograph the installed four-inch V4 Blender assembly. All state changes are in memory."""
import bpy, math, json, os
from pathlib import Path
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
out=root/'review/front-mount-r1';out.mkdir(exist_ok=True)
s=bpy.context.scene;cam=s.camera
studio=bpy.data.collections['05 · Photo studio']
display=bpy.data.collections['03 · Removable display and its flex']
carrier=bpy.data.collections['06 · Independent LCD carrier and retaining tape']
trim=bpy.data.collections['07 · Optional squiggle accessory']
trim.hide_viewport=False
bpy.context.view_layer.update()
module=set(display.objects)|set(carrier.objects)
studio_objects=set(studio.objects)
world={o:o.matrix_world.copy() for o in s.objects if o not in studio_objects and not o.parent}
visible={o:o.hide_render for o in s.objects}
flip=Matrix.Rotation(math.pi,4,'Y')
ident=Matrix.Identity(4)
s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=12
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
s.render.resolution_percentage=100
shots=[
 ('carrier-installed',(0,0,3),(0,0,1),177,(730,1150)),
 ('frame-installed',(0,0,3),(0,0,1),177,(730,1150)),
 ('module-underside',(0,40,-4),(.23,-.42,1.52),103,(990,870)),
 ('board-under-display',(0,40,2),(.05,-.18,1.6),105,(990,870)),
 ('frame-lift',(0,38,13),(.85,-1.15,.74),145,(1060,850)),
 ('seated-edge',(34,8,3),(1,-.65,.47),60,(1020,660))]
landmarks={}
accessory=bpy.data.objects['Optional squiggle accessory'];home=accessory.location.copy()
for shot,aim,eye,span,dims in shots:
    if os.environ.get('LAB_FRONT_SHOT') and os.environ['LAB_FRONT_SHOT']!=shot:continue
    underside=shot=='module-underside'
    basis=ident if underside else flip
    for o,m in world.items():o.matrix_world=basis@m
    for o in s.objects:
        o.hide_render=visible[o] or (underside and o not in module and o not in studio_objects)
    display.hide_render=carrier.hide_render=(shot=='board-under-display')
    trim.hide_render=shot not in ('frame-installed','frame-lift')
    accessory.location=home.copy()
    if shot=='frame-lift':accessory.location.z+=24
    bpy.data.objects['Studio floor'].location.z=-8.9 if underside else -13.42
    bpy.context.view_layer.update()
    back=Vector(eye).normalized();reference=Vector((0,0,1)) if shot=='frame-lift' else Vector((0,1,0))
    right=reference.cross(back).normalized()
    up=back.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+back*245;cam.data.type='ORTHO';cam.data.ortho_scale=span
    cam.data.dof.use_dof=False
    s.render.resolution_x,s.render.resolution_y=dims
    s.render.filepath=str(out/f'LAB-40-screen-{shot}-r1.jpg')
    bpy.context.view_layer.update()
    if shot in ('module-underside','board-under-display'):
        parts={'tape':(36,75.1,-4.72),'hook':(-40.15,4.32,.25),'tail':(-.125,17.65,-2.18),
               'datum':(-35.2,s['board_mid_y_mm']-39.5,1.6),
               'socket':(.125,s['board_mid_y_mm']-89.717388,3),
               'ledge':(-36.2,43,-4.66)}
        landmarks[shot]={}
        for n,v in parts.items():
            pos=world_to_camera_view(s,cam,Vector(v))
            landmarks[shot][n]=[round(pos.x*dims[0]),round((1-pos.y)*dims[1])]
    bpy.ops.render.render(write_still=True)
if not os.environ.get('LAB_FRONT_SHOT'):(out/'front-mount-landmarks-r1.json').write_text(json.dumps(landmarks,indent=2)+'\n')
