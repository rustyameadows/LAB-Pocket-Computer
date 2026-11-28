"""Matched views of each populated host with the panel and carrier always installed."""
import math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Quaternion,Vector
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene;code=s['panel_code'];base=bpy.data.objects['LAB Pocket assembly'];camera=s.camera
trim=bpy.data.collections['07 · Optional squiggle accessory'];trim.hide_viewport=False
accessory=bpy.data.objects['Optional squiggle accessory'];home=accessory.location.copy()
shots=sys.argv[sys.argv.index('--')+2:] or ('front','oblique','rear','lifted')
for shot in shots:
    for state in (('carrier-only','separate') if shot=='lifted' else ('carrier-only','accessory-on')):
        on=state!='carrier-only';trim.hide_render=not on;accessory.location=home.copy()
        if shot=='lifted' and on:accessory.location.z+=22
        base.rotation_euler.y=math.pi if shot=='rear' else 0
        bpy.data.objects['Studio floor'].location.z=(-(s['accessory_face_z'] if on else s['carrier_face_z'])-.07 if shot=='rear' else -8.08)
        aim=Vector((0,0,2));roll=0
        if shot=='front':eye,span,dims=(0,-.001,1),182,(960,1250)
        elif shot=='rear':eye,span,dims=(-.35,-.48,1.8),185,(1000,1200);roll=5
        elif shot=='lifted':eye,span,dims=(1.28,-.85,1.04),210,(1110,1170);aim.y=4;aim.z=9;roll=-5
        else:eye,span,dims=(.58,-.78,1.7),185,(1050,1200);roll=-10
        back=Vector(eye).normalized();right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right).normalized()
        camera.rotation_euler=(Matrix((right,up,back)).transposed().to_quaternion()@Quaternion(Vector((0,0,1)),math.radians(roll))).to_euler()
        camera.data.type='ORTHO' if shot=='front' else 'PERSP';camera.data.lens=76;camera.data.ortho_scale=span
        camera.location=aim+back*(span*76/36);camera.data.dof.use_dof=False
        s.render.resolution_x,s.render.resolution_y=dims;s.render.resolution_percentage=100
        s.render.threads_mode='FIXED';s.render.threads=10;s.cycles.samples=32;s.cycles.use_denoising=True
        s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=93
        s.render.filepath=str((out/f'LAB-S31-{code}-{shot}-{state}-r6.jpg').resolve());bpy.ops.render.render(write_still=True)
        print('RENDER',code,shot,state,flush=True)
