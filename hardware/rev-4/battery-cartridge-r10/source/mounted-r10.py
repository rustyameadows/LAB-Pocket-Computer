"""Start from the populated Pocket model used for the R7 mechanical review."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
r7,r10=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
s=bpy.context.scene
origin=bpy.data.objects['jauch lid'].location.copy()
old_pack=('BT1 ·','jauch tray','jauch lid','Closure shank','Mount shank','Flush upper screw head',
          'Underside screw head','Captive M2','Terminal PCB','Upper termination','Insulated factory',
          'Semitec JT sensor','Insulated sensor tail','LAB  /','4820 mAh','V+ gold','TS gold','GND gold','RATE gold')
for o in s.objects:
    if o.name.startswith(old_pack):o.hide_render=True
# The host in this scene is the R7 six-contact mechanical concept.
for prefix in ('Harwin loaded','Spring solder land'):
    sample=bpy.data.objects[prefix]
    for dx in (-3.2,12.8):
        o=sample.copy();s.collection.objects.link(o);o.location.x+=dx
def material(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=.44
    return m
def add(path,mat):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.materials.append(mat);o.location=origin
    o.data.set_sharp_from_angle(angle=math.radians(32))
    for p in o.data.polygons:p.use_smooth=True
    return o
base=add(r7/'mechanical/jauch-base-r7.stl',material('R7 base',(.105,.205,.165)))
shell=add(r10/'mechanical/LAB-40-standard-hills-recess-r10.stl',material('Sage',(.23,.49,.38)))
foot=add(r10/'mechanical/LAB-40-starter-insert-r10.stl',material('Coral',(.76,.195,.115)))
foot.location=origin+Vector((0,44.2,10.86))
other=foot.copy();s.collection.objects.link(other);other.location=origin+Vector((0,-45.4,10.86))
s.cycles.samples=30;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=12
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94;s.render.resolution_percentage=100
s.render.filepath=str(r10/'review/LAB-40-mounted-inserts-r10.jpg')
bpy.ops.render.render(write_still=True)
