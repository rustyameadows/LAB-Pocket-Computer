"""Render both sides from the released KiCad GLB, using Blender in background mode."""
from pathlib import Path
import bpy, math,sys
from mathutils import Vector
repo=Path(__file__).resolve().parents[1]
out=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(repo/'review/LAB-Key-Deck-r2.glb'))
# KiCad's GLB exporter emits neutral grey for its exposed pad meshes. Apply the
# physical ENIG finish to those two meshes without recolouring component leads.
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or not ob.data.materials:continue
 if ob.name.startswith('=>[0:1:1:') and ob.data.materials[0] and ob.data.materials[0].name=='mat_19':
  mat=ob.data.materials[0].copy();mat.name='ENIG pads'
  bs=mat.node_tree.nodes.get('Principled BSDF')
  if bs:
   bs.inputs['Base Color'].default_value=(.72,.43,.12,1);bs.inputs['Metallic'].default_value=.67;bs.inputs['Roughness'].default_value=.37
   ob.data.materials[0]=mat
objects=list(bpy.context.scene.objects)
root=bpy.data.objects.new('board fixture',None);bpy.context.collection.objects.link(root)
for obj in objects:
 if obj.parent is None:obj.parent=root
def bounds():
 bpy.context.view_layer.update()
 return [ob.matrix_world@Vector(p) for ob in objects if ob.type=='MESH' for p in ob.bound_box]
corners=bounds();height=max(p.y for p in corners)-min(p.y for p in corners)
root.scale=(16.4/height,)*3
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=680;scene.render.resolution_y=1160;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Soft studio');scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.68,.73,.78,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.48
def point(obj,at):obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def softbox(x,y,z,size,watts):
 bpy.ops.object.light_add(type='AREA',location=(x,y,z));light=bpy.context.object;light.data.energy=watts;light.data.shape='DISK';light.data.size=size;point(light,(0,0,0))
softbox(-9,4,17,12,1700);softbox(8,-5,11,8,1000);softbox(6,10,6,6,640)
bpy.ops.object.camera_add(location=(1.8,-7.5,32));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=17.8
cam.data.clip_start=.1;scene.camera=cam
# Set the camera axes explicitly so the top of the PCB always points up on the page.
from mathutils import Matrix
look=(Vector((0,0,.1))-cam.location).normalized()
right=look.cross(Vector((0,1,0))).normalized()
up=right.cross(look).normalized()
cam.rotation_euler=Matrix((right,up,-look)).transposed().to_euler()
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.03));floor=bpy.context.object
mat=bpy.data.materials.new('warm studio surface');mat.diffuse_color=(.63,.65,.64,1);floor.data.materials.append(mat)
for side,angle in [('front',0),('rear',math.pi)]:
 root.rotation_euler.y=angle;root.location=(0,0,0);corners=bounds()
 root.location=(-(max(p.x for p in corners)+min(p.x for p in corners))/2,-(max(p.y for p in corners)+min(p.y for p in corners))/2,-min(p.z for p in corners))
 scene.render.filepath=str(out/(side+'-studio-r2.png'));bpy.ops.render.render(write_still=True)
