"""Blender background bake of unlit optical windows, CAD geometry and camera references."""
from pathlib import Path
import argparse
import subprocess
import sys
import tempfile
import bpy
import numpy as np
from mathutils import Matrix
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from cameras import SHOTS, pose

parser = argparse.ArgumentParser()
parser.add_argument('cache',type=Path)
parser.add_argument('--oidn',type=Path)
parser.add_argument('--threads',type=int,default=14)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
cache = args.cache.resolve()
cache.mkdir(parents=True,exist_ok=True)
scene = bpy.context.scene
cam = scene.camera
scene.render.threads_mode='FIXED'; scene.render.threads=args.threads; scene.render.use_persistent_data=True
scene.render.resolution_x=1120; scene.render.resolution_y=1400; scene.render.resolution_percentage=100
scene.render.engine='CYCLES'; scene.cycles.samples=12; scene.cycles.use_adaptive_sampling=True
scene.cycles.use_animated_seed=False; scene.cycles.seed=47
scene.cycles.use_denoising=not bool(args.oidn); scene.cycles.max_bounces=6
cam.data.type='PERSP'; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36; cam.data.dof.use_dof=False
cam.data.clip_start=.32; cam.data.clip_end=1700
bpy.data.collections['03 · Removable display and its flex'].hide_render=False
bpy.data.objects['LAB Pocket assembly'].rotation_euler.y=0
bpy.data.objects['Studio floor'].location.z=-8.095
lcd=bpy.data.objects['LCD active image']
bs=lcd.data.materials[0].node_tree.nodes.get('Principled BSDF')
for link in list(bs.inputs['Emission Color'].links):
    lcd.data.materials[0].node_tree.links.remove(link)
bs.inputs['Emission Color'].default_value=(.014,.015,.012,1)

# Bake a neutral, unpowered die. Its dynamic emission and local irradiance are added in the film pass.
for i in range(1,33):
    mat=bpy.data.materials['LED%d emitting die'%i if i>=13 else 'LED%d perimeter color'%i]
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.18,.19,.17,1)
    bs.inputs['Emission Strength'].default_value=0.

bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
dies = {}
if not all((cache/name).is_file() for name in ('board.f32','rear-dies.f32','rear-centers.f32','front-dies.f32','front-centers.f32')):
    with (cache/'board.f32').open('wb') as body:
        for ob in scene.objects:
            if ob.type!='MESH' or ob.hide_render or ob in (bpy.data.objects['Studio floor'],lcd):
                continue
            obj=ob.evaluated_get(deps); mesh=obj.to_mesh(); mesh.calc_loop_triangles()
            xyz=np.empty(3*len(mesh.vertices),dtype=np.float32)
            mesh.vertices.foreach_get('co',xyz)
            world=np.array(obj.matrix_world)
            xyz=xyz.reshape(-1,3) @ world[:3,:3].T + world[:3,3]
            triangles=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
            mesh.loop_triangles.foreach_get('vertices',triangles)
            corners=xyz[triangles].astype('<f4')
            corners.tofile(body)
            if ob.name.startswith('LED') and ' perimeter color' in ' '.join(
                    slot.material.name for slot in ob.material_slots if slot.material):
                index=int(ob.name.split(' ')[0][3:])-1
                slot_index=next(i for i,slot in enumerate(ob.material_slots)
                                if slot.material and slot.material.name.endswith(' perimeter color'))
                mat_indices=np.empty(len(mesh.loop_triangles),dtype=np.int32)
                mesh.loop_triangles.foreach_get('material_index',mat_indices)
                dies[index]=corners.reshape(-1,3,3)[mat_indices==slot_index].reshape(-1,3)
            elif ob.name.startswith('LED') and ' · Optical window' in ob.name:
                index=int(ob.name.split(' ')[0][3:])-1
                dies[index]=corners
            obj.to_mesh_clear()
    assert sorted(dies)==list(range(32))
    for bank,first,count in [('rear',0,12),('front',12,20)]:
        centers=[]
        with (cache/(bank+'-dies.f32')).open('wb') as f:
            for i in range(count):
                geom=dies[first+i]
                tags=np.full((len(geom),1),i,dtype=np.float32)
                np.hstack((geom,tags)).astype('<f4').tofile(f)
                centers.append((geom.max(axis=0)+geom.min(axis=0))*.5)
        np.array(centers,dtype='<f4').tofile(cache/(bank+'-centers.f32'))

def render(dest):
    if not args.oidn:
        scene.render.image_settings.file_format='JPEG'; scene.render.image_settings.quality=97
        scene.render.filepath=str(dest); bpy.ops.render.render(write_still=True); return
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        folder=Path(tmp); exr=folder/'photo.exr'
        scene.render.image_settings.file_format='OPEN_EXR'; scene.render.image_settings.color_depth='16'
        scene.render.image_settings.color_mode='RGB'; scene.render.filepath=str(exr)
        bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(str(exr),check_existing=False); w,h=im.size
        rgba=np.empty((h,w,4),dtype=np.float32); im.pixels.foreach_get(rgba.ravel())
        with (folder/'in.pfm').open('wb') as f:
            f.write(f'PF\n{w} {h}\n-1.0\n'.encode()); rgba[:,:,:3].astype('<f4').tofile(f)
        subprocess.run([str(args.oidn),'--device','cpu','--threads',str(args.threads),'--hdr',str(folder/'in.pfm'),'-o',str(folder/'out.pfm'),'--quality','balanced'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
        with (folder/'out.pfm').open('rb') as f:
            for _ in range(3): f.readline()
            clean=np.fromfile(f,dtype='<f4').reshape(h,w,3)
        rgba[:,:,:3]=clean*.993+rgba[:,:,:3]*.007; rgba[:,:,3]=1.
        im.pixels.foreach_set(rgba.ravel()); im.update()
        scene.render.image_settings.file_format='JPEG'; scene.render.image_settings.color_depth='8'
        scene.render.image_settings.quality=97
        im.save_render(str(dest),scene=scene); bpy.data.images.remove(im)
for shot in range(len(SHOTS)):
    for mark in range(3):
        dest=cache/('%02d-%d.jpg'%(shot,mark))
        if dest.is_file(): continue
        camera,projection,_=pose(shot,mark*.5,1.17)
        cam.matrix_world=Matrix(camera.tolist()); cam.data.lens=projection[1,1]*18
        bpy.context.view_layer.update(); render(dest)
        print('PLATE',dest.name,flush=True)
