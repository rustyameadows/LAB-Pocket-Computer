"""Blender background script. Arguments after -- are R7, R8, and image scratch."""
from pathlib import Path
import math, sys
import bpy
from mathutils import Vector, Matrix
r7,r8,images=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
images.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=12
scene.render.film_transparent=True;scene.render.image_settings.color_mode='RGBA'
world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.86,.92,1,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.32
def material(name,color,rough,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m
sage=material('Sage shell',(.23,.49,.38),.37)
green=material('Deep sage base',(.105,.205,.165),.41)
coral=material('Coral foot',(.76,.195,.115),.59)
steel=material('Stainless steel',(.44,.47,.49),.24,.83)
def light(name,position,power,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=position
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-64,-68,113),125000,75)
light('Edge',(20,83,60),105000,46)
light('Fill',(106,-65,72),31000,85)
def mesh(path,mat):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.materials.append(mat)
    # Split normals at intentional hard edges so the flat floor, ledge and top stay flat.
    o.data.set_sharp_from_angle(angle=math.radians(32))
    for p in o.data.polygons:p.use_smooth=True
    return o
def screw(y):
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=.80,radius2=1.50,depth=.70,location=(0,y,10.95))
    o=bpy.context.object;o.name='M1.6 flush mount';o.data.materials.append(steel)
    for angle in (0,math.pi/2):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(0,y,11.29))
        tool=bpy.context.object;tool.dimensions=(.32,1.78,.55)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        tool.rotation_euler.z=angle
        mod=o.modifiers.new('Cross recess','BOOLEAN');mod.object=tool;mod.operation='DIFFERENCE'
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(tool,do_unlink=True)
    return o
cam=bpy.data.objects.new('Product camera',bpy.data.cameras.new('Ortho'));scene.collection.objects.link(cam)
scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=800
def shot(name,aim,eye,scale,res):
    eye=Vector(eye).normalized();ref=Vector((0,1,0));right=ref.cross(eye).normalized();up=eye.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,eye)).transposed().to_quaternion().to_euler();cam.location=Vector(aim)+eye*200
    cam.data.ortho_scale=scale;scene.render.resolution_x,scene.render.resolution_y=res;scene.render.resolution_percentage=100
    scene.render.filepath=str(images/(name+'.png'));bpy.ops.render.render(write_still=True)
base=mesh(r7/'mechanical/jauch-base-r7.stl',green)
foot=mesh(r8/'mechanical/LAB-40-universal-pill-foot-r8.stl',coral);foot.location=(0,44.2,11.3)
near=foot.copy();scene.collection.objects.link(near);near.location=(0,-45.4,11.3)
for y in (44.2,-45.4):screw(y)
for style in ('hills','dunes'):
    shell=mesh(r8/f'mechanical/LAB-40-standard-{style}-shell-r8.stl',sage)
    shot(style,(0,0,5.5),(.52,-.80,1.36),113,(860,960))
    if style=='hills':
        near.location.z+=8.8
        shot('lifted',(0,-45,13),(.27,-1.42,.92),53,(1000,600))
        near.hide_render=True
        shot('socket',(0,-45,11.2),(.07,-.54,1.25),48,(1000,510))
        near.hide_render=False;near.location.z-=8.8
        # Look directly along X to show both pads sharing one desk plane.
        eye=Vector((1,0,0));cam.rotation_euler=Matrix(((0,1,0),(0,0,1),(1,0,0))).transposed().to_quaternion().to_euler()
        cam.location=Vector((0,0,7))+eye*200;cam.data.ortho_scale=108
        scene.render.resolution_x,scene.render.resolution_y=1400,250
        scene.render.filepath=str(images/'profile.png');bpy.ops.render.render(write_still=True)
    shell.hide_render=True
