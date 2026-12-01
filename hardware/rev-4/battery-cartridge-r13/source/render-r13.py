"""Render the exported standard cartridge parts and the actual two-object plate."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector,Matrix
out,images=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def mat(name,rgb,rough=.45,metal=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    return m
def model(name,material):
    bpy.ops.wm.stl_import(filepath=str((out/'mechanical'/name).resolve()))
    o=bpy.context.object;o.data.materials.append(material);return o
def aim(o,pt):
    o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,xyz,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.size=size;data.color=color
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=xyz;aim(o,(0,0,0))
green=mat('Sage',(.28,.48,.39))
coral=mat('Coral',(.78,.31,.20))
tray=model('adafruit328-contact-base-r13.stl',green)
shell=model('standard-dunes-lid-r13.stl',coral)
bpy.ops.mesh.primitive_plane_add(size=2400,location=(0,0,-.03))
plane=bpy.context.object;plane.data.materials.append(mat('Warm studio',(.43,.47,.47),.78))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Product view'));scene.collection.objects.link(cam)
scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=2000
light('Top left',(-85,-82,140),245000,90,(1,.94,.89))
light('Rim',(45,80,78),142000,60,(.9,.94,1))
light('Fill',(110,-90,65),35000,75,(1,1,1))
world=bpy.data.worlds.new('Studio world');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.7,.77,.81,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.27
scene.render.engine='CYCLES';scene.cycles.samples=28;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=10
scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
def frame(name,width,height,scale,eye,focus):
    direction=Vector(eye).normalized();center=Vector(focus)
    cam.location=center+direction*250
    right=Vector((0,1,0)).cross(direction).normalized();up=direction.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,direction)).transposed().to_quaternion().to_euler()
    cam.data.ortho_scale=scale
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.filepath=str((images/(name+'.png')).resolve());bpy.ops.render.render(write_still=True)
# Turn the lid upside down to look into its cavity. Its actual bottom plate is upright.
shell.rotation_euler.y=math.pi;shell.location=(-42,0,13.62);tray.location=(42,0,-.05)
frame('open',1280,710,194,(.34,-1.16,1.36),(0,0,4))
# Print-orientation thumbnail. Both short-end pocket openings face away from support patches.
shell.rotation_euler.y=0;shell.rotation_euler.x=math.radians(65)
q=shell.rotation_euler.to_matrix()
shell.location=(43,0,-min((q@v.co).z for v in shell.data.vertices))
tray.location=(-40,0,-.05)
frame('plate',730,700,185,(.46,-1.25,.83),(0,0,22))
# The same exported mesh, closed. Show the texture and the small lower end screw seat.
shell.rotation_euler.x=0;shell.location=(0,0,-.05);tray.location=(0,0,-.05)
frame('closed',580,500,112,(.45,-1.12,.83),(0,0,5))
