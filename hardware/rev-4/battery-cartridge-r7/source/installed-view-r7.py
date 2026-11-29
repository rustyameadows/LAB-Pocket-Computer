"""Run in the R4 four-contact host mechanical scene. The two extra springs occupy the R7 overlay coordinates."""
import sys,bpy
from pathlib import Path
from mathutils import Vector
out,tmp=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
s=bpy.context.scene
origin=bpy.data.objects['jauch lid'].location.copy(); camera=s.camera
for obj in s.objects:
    if obj.name.startswith(('BT1 ·','jauch tray','jauch lid','Closure shank','Mount shank','Underside screw head','Captive M2','Terminal PCB','Upper termination','Insulated factory','Semitec JT sensor','Insulated sensor tail','LAB  /','4820 mAh','V+ gold','TS gold','GND gold','RATE gold')):
        obj.hide_render=True
heads=[o for o in s.objects if o.name.startswith('Flush upper screw head')]
for o in heads: o.location.z+=11.30-(o.location.z-origin.z+.35)
def material(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=.39;return m
def mesh(fn,m,smooth):
    bpy.ops.wm.stl_import(filepath=str(out/'mechanical'/fn));ob=bpy.context.object;ob.location=origin;ob.data.materials.append(m)
    if smooth:
        for p in ob.data.polygons:p.use_smooth=True
    return ob
base=mesh('jauch-base-r7.stl',material('R7 base',(.16,.31,.24)),False)
shell=mesh('standard-hills-shell-r7.stl',material('R7 hills',(.38,.68,.5)),True)
for prefix in ('Harwin free','Harwin loaded','Spring solder land'):
    sample=bpy.data.objects[prefix]
    for dx in (-3.2,12.8):
        o=sample.copy();s.collection.objects.link(o);o.location.x+=dx
s.cycles.samples=20;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=12
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92;s.render.resolution_percentage=100
for mounted in (True,False):
    for o in [base,shell,*heads]:o.hide_render=not mounted
    for o in s.objects:
        if o.name.startswith('Harwin free'):o.hide_render=mounted
        if o.name.startswith('Harwin loaded'):o.hide_render=not mounted
    s.render.filepath=str(out/'review'/('LAB-40-R7-mounted-r7.jpg' if mounted else 'LAB-40-host-six-springs-r7.jpg'))
    bpy.ops.render.render(write_still=True)
