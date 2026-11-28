"""Render paired review views from the saved mounted assembly. Units are millimetres."""
import argparse
from pathlib import Path
import math,sys
import bpy
from mathutils import Matrix,Quaternion,Vector
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path);parser.add_argument('--proof',action='store_true')
parser.add_argument('--shots',nargs='+',default=['front','oblique','rear','module-back','released','front-released','edge'])
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);args.out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene;code=s['panel_code'];root=bpy.data.objects['LAB Pocket assembly'];camera=s.camera
panel=bpy.data.collections['03 · Removable display and its flex'];frame=bpy.data.collections['06 · Integrated squiggle carrier']
layers=[c for c in s.collection.children if c.name[:2] in ('01','02','03','04','06')]
cy=s['carrier_centre_y'];face=s['carrier_face_z']
for shot in args.shots:
    rear=shot in ('rear','module-back')
    for c in layers:c.hide_render=(c not in (panel,frame) if shot=='module-back' else (shot in ('released','front-released') and c in (panel,frame)))
    root.rotation_euler.y=math.pi if rear else 0
    bpy.data.objects['Studio floor'].location.z=(-face-.06 if rear else -8.08)
    aim=(0,0,1)
    if shot in ('front','front-released'):
        disp=(0,-.001,1);span=183;roll=0;res=(1000,1340)
    elif shot=='module-back':
        disp=(.31,-.70,1.55);span=116;roll=-6;res=(1230,1100);aim=(0,cy,-4)
    elif shot=='edge':
        disp=(-1.1,-.65,.75);span=103;roll=-17;res=(1260,900);aim=(0,cy-4,3)
    else:
        disp=(.58,-.78,1.7) if not rear else (-.35,-.48,1.8);span=185;roll=-10 if not rear else 5;res=(1120,1280)
    aim=Vector(aim);eye=Vector(disp).normalized();right=Vector((0,1,0)).cross(eye).normalized();up=eye.cross(right).normalized()
    camera.rotation_euler=(Matrix((right,up,eye)).transposed().to_quaternion()@Quaternion(Vector((0,0,1)),math.radians(roll))).to_euler()
    camera.data.type='ORTHO' if shot in ('front','front-released') else 'PERSP';camera.data.lens=76;camera.data.ortho_scale=span
    camera.location=aim+eye*(span*76/36);camera.data.dof.use_dof=False
    s.render.resolution_x,s.render.resolution_y=res;s.render.resolution_percentage=42 if args.proof else 100
    s.render.threads_mode='FIXED';s.render.threads=8;s.cycles.samples=8 if args.proof else 48
    s.cycles.use_denoising=True;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
    s.render.filepath=str((args.out/f'LAB-S31-{code}-squiggle-{shot}-r5.jpg').resolve())
    bpy.ops.render.render(write_still=True);print('RENDER',code,shot,flush=True)
