"""Start from the populated Pocket model used for the R7 mechanical review."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
r7,r8=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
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
heights=[]
for o in s.objects:
    if o.type not in ('MESH','CURVE','FONT') or o.hide_render or any(c.hide_render or c.name.startswith('05 ·') for c in o.users_collection):continue
    h=max((o.matrix_world@Vector(v)).z for v in o.bound_box)
    heights.append((h,o.name))
high,part=max(heights)
assert high<12.40 and abs(origin.z)<.001
(r8/'validation/host-desk-r8.json').write_text(json.dumps({'host_scene':bpy.path.basename(bpy.data.filepath),
    'highest_rear_host_component':part,'component_max_bb_mm':round(high,3),
    'standard_foot_plane_mm':14.15,'slim_foot_plane_mm':12.40},indent=2)+'\n')
def material(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=.44
    return m
def add(path,mat):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.materials.append(mat);o.location=origin
    o.data.set_sharp_from_angle(angle=math.radians(32))
    for p in o.data.polygons:p.use_smooth=True
    return o
base=add(r7/'mechanical/jauch-base-r7.stl',material('R8 base',(.105,.205,.165)))
shell=add(r8/'mechanical/LAB-40-standard-hills-shell-r8.stl',material('Sage',(.23,.49,.38)))
foot=add(r8/'mechanical/LAB-40-universal-pill-foot-r8.stl',material('Coral',(.76,.195,.115)))
foot.location=origin+Vector((0,44.2,11.30))
other=foot.copy();s.collection.objects.link(other);other.location=origin+Vector((0,-45.4,11.30))
s.cycles.samples=30;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=12
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94;s.render.resolution_percentage=100
s.render.filepath=str(r8/'review/LAB-40-mounted-pill-feet-r8.jpg')
bpy.ops.render.render(write_still=True)
