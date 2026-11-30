"""Render the checked meshes in the R4 rear-board scene. Args after --: rev4, R12 output."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Matrix, Vector

rev4, out = (Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:])
scene = bpy.context.scene
origin = bpy.data.objects['jauch lid'].location.copy()
cam = scene.camera
old_pack = ('BT1 ·','jauch tray','jauch lid','Closure shank','Mount shank','Flush upper screw head',
            'Underside screw head','Captive M2','Terminal PCB','Upper termination','Insulated factory',
            'Semitec JT sensor','Insulated sensor tail','LAB  /','4820 mAh','V+ gold','TS gold','GND gold','RATE gold',
            'Harwin free')
for obj in scene.objects:
    if obj.name.startswith(old_pack):
        obj.hide_render = True
for prefix in ('Harwin loaded','Spring solder land'):
    sample = bpy.data.objects[prefix]
    for dx in (-3.2,12.8):
        obj = sample.copy()
        scene.collection.objects.link(obj)
        obj.location.x += dx

def material(name,rgb,roughness):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value=(*rgb,1)
    node.inputs['Roughness'].default_value=roughness
    return m

def part(path,mat,offset=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj=bpy.context.object
    obj.data.materials.append(mat)
    obj.location=origin+Vector(offset)
    obj.data.set_sharp_from_angle(angle=math.radians(34))
    for poly in obj.data.polygons:
        poly.use_smooth=True
    return obj

coral=material('Frame 18 · terracotta satin',(.64,.175,.090),.34)
feet=material('Screw foot · dark warm graphite',(.066,.050,.047),.58)
base=part(rev4/'battery-cartridge-r7/mechanical/jauch-base-r7.stl',coral)
shell=part(out/'mechanical/LAB-40-standard-triple-reed-shell-r12.stl',coral)
foot_file=rev4/'battery-cartridge-r10/mechanical/LAB-40-starter-insert-r10.stl'
pack=[base,shell]+[part(foot_file,feet,(0,y,10.86)) for y in (44.2,-45.4)]
floor=bpy.data.objects['Studio floor']
floor.data.materials.clear()
floor.data.materials.append(material('Studio · blue slate',(.13,.175,.192),.74))
scene.render.engine='CYCLES'
scene.cycles.samples=42
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=14
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=96
scene.render.film_transparent=False

def shot(stem,aim,direction,scale,res):
    eye=Vector(direction).normalized()
    right=Vector((0,1,0)).cross(eye).normalized()
    up=eye.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,eye)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+eye*230
    cam.data.type='ORTHO'
    cam.data.ortho_scale=scale
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.filepath=str(out/'review'/f'LAB-40-triple-reed-{stem}-r12.jpg')
    bpy.ops.render.render(write_still=True)

shot('mounted',(0,0,0),(.19,-.31,1.49),178,(670,1050))
for obj in scene.objects:
    if obj.type in ('MESH','CURVE','FONT','EMPTY') and obj not in pack and obj!=floor:
        obj.hide_render=True
floor.location.z=.045
shot('shell',origin+Vector((0,0,5.1)),(.85,-1.05,1.18),108,(840,940))
shot('detail',origin+Vector((21.6,-42.8,6.0)),(1.08,-1.30,.76),53,(1000,600))

shot('long-side',origin+Vector((0,0,6)),(2.5,-.55,.73),106,(690,1050))
