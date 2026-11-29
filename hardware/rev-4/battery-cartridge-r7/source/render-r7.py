"""Render the finished CAD. blender -b -P render-r7.py -- OUTPUT TEMP."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
out,tmp=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
tmp.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.render.engine='CYCLES';scene.cycles.samples=14;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=12
scene.render.film_transparent=True;scene.render.image_settings.color_mode='RGBA'
world=bpy.data.worlds.new('Ambient');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.8,.87,1,1);world.node_tree.nodes['Background'].inputs[1].default_value=.48
def mat(n,rgb,metal=0,rough=.42):
    m=bpy.data.materials.new(n);m.diffuse_color=(*rgb,1);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
sage=mat('Hills and Dunes · sage',(.38,.68,.5));base=mat('Bottom plate · dark sage',(.16,.31,.24));pcb=mat('Contact board · deep green',(.024,.12,.072));foil=mat('Protected pouch envelope',(.65,.69,.72),.68,.32);gold=mat('Contact plating',(.89,.55,.12),.66,.26);black=mat('Return wire',(.021,.027,.034));red=mat('Positive wire',(.64,.048,.038));ntc=mat('NTC and film tails',(.74,.48,.20));cream=mat('Mated connector envelope',(.9,.87,.79));nickel=mat('Flush screw heads',(.41,.44,.46),.72,.3);slot=mat('Drive',(.075,.083,.092))
def light(name,pos,en,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=en;data.shape='DISK';data.size=size
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
light('Large key',(-65,-60,125),155000,80);light('Raking light',(35,100,50),75000,45);light('Fill',(102,-72,65),41000,85)
cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Ortho'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=1000
pieces=[]
def addstl(path,material):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.materials.append(material);pieces.append(o)
    if 'shell' in path.name:
        for f in o.data.polygons:f.use_smooth=True
    return o
def box(name,x,y,z,w,h,d,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.name=name;o.dimensions=(w,h,d);o.data.materials.append(m);pieces.append(o);return o
def cap(x,y,z):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=1.46,depth=.035,location=(x,y,z));o=bpy.context.object;o.data.materials.append(nickel);pieces.append(o)
    return [o,box('Drive',x,y,z+.021,1.66,.23,.015,slot),box('Drive',x,y,z+.021,.23,1.66,.015,slot)]
def shot(n,objs,eye,scale,focus,res):
    for o in pieces:o.hide_render=o not in objs
    eye=Vector(eye).normalized();right=Vector((0,0,1)).cross(eye).normalized();up=eye.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,eye)).transposed().to_quaternion().to_euler();cam.location=Vector(focus)+eye*235
    cam.data.ortho_scale=scale;scene.render.resolution_x,scene.render.resolution_y=res;scene.render.resolution_percentage=100
    scene.render.filepath=str(tmp/(n+'.png'));bpy.ops.render.render(write_still=True)
d=out/'mechanical'
for kind in ('jauch','adafruit328','batteryspace'):
    slab=addstl(d/f'{kind}-base-r7.stl',base);cell=addstl(d/f'{kind}-protected-pack-gauge-r7.stl',foil);t=addstl(d/'terminal-board-envelope-r7.stl',pcb);core=[slab,t]
    for x in [-8,-4.8,-1.6,1.6,4.8,8]:core.append(box('Underside hard gold',x,-39.7,1.493,2.25,3.25,.016,gold))
    for side,y in [(-1,-40.14),(-1,-38.63),(-1,-45.65),(1,-38.63),(1,-40.14),(1,-45.65),(-1,-43.2),(1,-43.2)]:
        core.append(box('Harness land',side*27.1,y,2.106,2.15,1.15,.018,gold))
    leads=[]
    for f in sorted((out/'review/assembly-parts-r7').glob(kind+'-*-r7.stl')):
        m=nickel if 'solder-joint' in f.name else red if 'positive' in f.name else ntc if 'NTC' in f.name else cream if 'mated' in f.name else black
        leads.append(addstl(f,m))
    loaded=core+[cell]+leads
    shot(kind+'-open',loaded,(.12,-.48,1.0),112,(0,0,3),(770,780))
    if kind=='jauch':
        shot('contacts',core,(.04,-.38,-1),41,(0,-39.5,1.4),(860,390))
        for style in ('hills','dunes'):
            shell=addstl(d/f'standard-{style}-shell-r7.stl',sage)
            tops=cap(0,44.2,11.235)+cap(0,-45.4,11.235)
            shot(style,loaded+[shell]+tops,(.92,-.4,.56),123,(0,0,5),(950,480))
            if style=='hills':
                shell.location.z=33
                shot('lifted',loaded+[shell],(.92,-.42,.46),138,(0,0,22),(1010,670))
                shell.location.z=0
