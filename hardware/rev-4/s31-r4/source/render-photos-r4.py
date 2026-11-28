"""Render repeatable, camera-matched pairs from a saved LAB R4 Blender scene."""
import argparse,math,sys,subprocess,tempfile
import numpy as np
from pathlib import Path
import bpy
from mathutils import Vector,Matrix,Quaternion
p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('--size',choices=('34','40'),required=True)
p.add_argument('--state',choices=['installed','removed','both'],default='both');p.add_argument('--shots',nargs='+')
p.add_argument('--oidn',type=Path,help='Path to the official oidnDenoise executable on builds without native denoising')
p.add_argument('--proof',action='store_true');p.add_argument('--threads',type=int,default=12)
opts=p.parse_args(sys.argv[sys.argv.index('--')+1:]);s=bpy.context.scene
mid=s['board_mid_y_mm'];height=s['board_height_mm'];lens_y=s['lens_xy'][1];bank_x,bank_y=s['capacitor_bank_xy']
cy=mid-lens_y
# Name, rear-facing, lens target in studio coordinates, eye direction, framing span,
# roll, resolution. Span uses the longer image dimension; the same cameras serve both states.
shots={
 'front':(False,(0,0,1),(0,-.001,1),184,0,(1120,1420)),
 'three-quarter':(False,(0,0,1),(.64,-.78,1.55),183,-13,(1240,1400)),
 'low-angle':(False,(0,-1,1),(-1.50,-1.1,.86),188,-56,(1440,1050)),
 'rear':(True,(0,0,1),(-.33,-.41,1.92),180,5,(1120,1420)),
 'display-edge':(False,(bank_x-101+9,mid-bank_y+3,3),(-.33,-.64,1.37),74,-9,(1400,940)),
 'keypad':(False,(-2,mid-160,4),(.27,.65,1.18),62,-10,(1400,940)),
 'rear-optics':(True,(0,cy+13,2),(-.20,-.29,1.5),84,4,(1400,960)),
}
panel=bpy.data.collections['03 · Removable display and its flex'];root=bpy.data.objects['LAB Pocket assembly'];floor=bpy.data.objects['Studio floor']
cam=s.camera;s.render.threads=opts.threads;s.cycles.samples=6 if opts.proof else 64
s.render.resolution_percentage=42 if opts.proof else 100;s.render.use_persistent_data=True
s.cycles.use_animated_seed=False;s.cycles.seed=47;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
out=opts.out.resolve();out.mkdir(parents=True,exist_ok=True)
def final_photo(file):
 if not opts.oidn or opts.proof:
  s.render.filepath=str(file);bpy.ops.render.render(write_still=True);return
 with tempfile.TemporaryDirectory() as tmp:
  scratch=Path(tmp);exr=scratch/'linear.exr';src=scratch/'linear.pfm';dst=scratch/'denoised.pfm'
  s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='32';s.render.image_settings.color_mode='RGB'
  s.render.filepath=str(exr);bpy.ops.render.render(write_still=True)
  img=bpy.data.images.load(str(exr),check_existing=False);w,h=img.size
  rgba=np.empty((h,w,4),dtype=np.float32);img.pixels.foreach_get(rgba.ravel())
  with src.open('wb') as out_f:
   out_f.write(f'PF\n{w} {h}\n-1.0\n'.encode());rgba[:,:,:3].astype('<f4').tofile(out_f)
  subprocess.run([str(opts.oidn.resolve()),'--device','cpu','--threads',str(opts.threads),'--hdr',str(src),'-o',str(dst),'--quality','high'],check=True,stdout=subprocess.DEVNULL)
  with dst.open('rb') as inp:
   assert inp.readline().strip()==b'PF' and inp.readline().strip()==f'{w} {h}'.encode() and float(inp.readline())<0
   clean=np.fromfile(inp,dtype='<f4').reshape(h,w,3)
  rgba[:,:,:3]=clean*.96+rgba[:,:,:3]*.04;rgba[:,:,3]=1;img.pixels.foreach_set(rgba.ravel());img.update()
  s.render.image_settings.file_format='JPEG';s.render.image_settings.color_depth='8';s.render.image_settings.quality=95
  img.save_render(str(file),scene=s);bpy.data.images.remove(img)

for name in (opts.shots or list(shots)):
 rear,aim,eye,span,roll,res=shots[name];root.rotation_euler.y=math.pi if rear else 0
 front_high=max(s['panel_top_z_mm'],5.9);floor.location.z=-front_high-.04 if rear else -8.095
 aim=Vector(aim);back=Vector(eye).normalized();up=Vector((0,1,0));right=up.cross(back).normalized();up=back.cross(right).normalized()
 axes=Matrix((right,up,back)).transposed().to_quaternion()@Quaternion(Vector((0,0,1)),math.radians(roll))
 cam.rotation_euler=axes.to_euler();cam.data.type='ORTHO' if name=='front' else 'PERSP';cam.data.ortho_scale=span
 cam.data.lens=72 if name in ('three-quarter','rear') else 83;cam.data.sensor_fit='AUTO';cam.data.sensor_width=36
 cam.location=aim+back*(span*cam.data.lens/36);cam.data.clip_start=.3;cam.data.clip_end=1500
 cam.data.dof.use_dof=name in ('display-edge','keypad','rear-optics') and not opts.proof
 cam.data.dof.focus_distance=(cam.location-aim).length;cam.data.dof.aperture_fstop=14.0
 s.render.resolution_x,s.render.resolution_y=res
 for state in ('installed','removed') if opts.state=='both' else (opts.state,):
  panel.hide_render=state=='removed'
  file=out/f'LAB-S31-{opts.size}-r4-screen-{state}-{name}.jpg'
  if file.exists() and file.stat().st_size>0:continue
  final_photo(file)
  print('FRAME READY',opts.size,state,name,flush=True)
