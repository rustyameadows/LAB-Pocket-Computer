"""Blender background preview from the exported STL, already in print orientation."""
import sys, math
from pathlib import Path
import bpy
from mathutils import Vector
model, dest=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(name,color,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    return m
def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def area(name,xyz,power,size,color):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=xyz;aim(o,(0,0,1))
bpy.ops.wm.stl_import(filepath=str(model.resolve()))
o=bpy.context.object;o.name='R4 front casting, 30 fixed tactile switches';o.location=(-40,-163.765/2,0)
o.data.materials.append(material('Matte PLA',(.73,.79,.74),.55))
bpy.ops.mesh.primitive_plane_add(size=1600,location=(0,0,-.04))
bpy.context.object.data.materials.append(material('Backdrop',(.072,.104,.103),.72))
area('Left softbox',(-110,-50,110),240000,82,(1,.95,.87))
area('Upper edge strip',(30,90,75),130000,60,(.81,.91,1))
area('Front fill',(100,-45,110),38000,110,(1,1,1))
cam=bpy.data.cameras.new('Front plate');cam.type='ORTHO';cam.ortho_scale=181;cam.clip_end=1000
ob=bpy.data.objects.new('Front plate',cam);scene.collection.objects.link(ob)
ob.location=(16,-85,260);aim(ob,(0,0,1));scene.camera=ob
world=bpy.data.worlds.new('Ambient');scene.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.70,.80,.80,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.23
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=10
scene.render.resolution_x=780;scene.render.resolution_y=990;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(dest.resolve());bpy.ops.render.render(write_still=True)
