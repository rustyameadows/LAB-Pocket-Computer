"""Blender background script. Arguments after -- are R7, R10, and image scratch."""
from pathlib import Path
import math, sys
import bpy
from mathutils import Vector, Matrix
r7,r10,images=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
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
def screw(y,face):
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=.80,radius2=1.45,depth=.65,location=(0,y,face-.325))
    o=bpy.context.object;o.name='M1.6 flush mount';o.data.materials.append(steel)
    for angle in (0,math.pi/2):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(0,y,face-.01))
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
piece=mesh(r10/'mechanical/LAB-40-starter-insert-r10.stl',coral)
piece.location=(0,44.2,10.86)
near=piece.copy(); scene.collection.objects.link(near); near.location=(0,-45.4,10.86)
for y in (44.2,-45.4):
    screw(y,10.25)
for style in ('hills','dunes'):
    shell=mesh(r10/f'mechanical/LAB-40-standard-{style}-recess-r10.stl',sage)
    shot(style,(0,0,5.5),(.52,-.80,1.36),113,(860,960))
    if style=='hills':
        detail=((0,-45.35,11.4),(.14,-1.22,.80),16,(1000,350))
        near.hide_render=True
        shot('open',*detail)
        near.hide_render=False
        shot('filled',*detail)
    shell.hide_render=True
