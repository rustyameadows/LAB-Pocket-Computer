"""Render the common host and both battery installations on the populated V4 scene.
blender -b LAB-40-installed-v4.blend -P render-r1.py -- <GLB exported from this board>
"""
from pathlib import Path
import sys,math
import bpy
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parents[1];doc=root/'review'
s=bpy.context.scene;org=Vector((0,s['board_mid_y_mm']-123,0));cam=s.camera
# The populated components and host datums stay put. Replace the old common board art.
for ob in list(s.objects):
    if ob.users_collection[0].name=='Scene Collection' and ob.type in ['MESH','CURVE','FONT']:
        if not ob.name.startswith(('Blind threaded boss','SMT mount land')):ob.hide_render=True
    if ob.name.startswith('R901 ·'):ob.hide_render=True
cells=bpy.data.collections['04 · Bonded pack and leads']
for ob in cells.objects:ob.hide_render=True
old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(Path(sys.argv[-1]).resolve()))
added=set(bpy.data.objects)-old
mats={o:o.matrix_world.copy() for o in added if o.type=='MESH'}
body=next(o for o in mats if o.data.name.endswith('_PCB'))
pts=[mats[body]@Vector(v) for v in body.bound_box];scale=1000 if max(v.x for v in pts)-min(v.x for v in pts)<1 else 1
base=Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation((-101,s['board_mid_y_mm'],0))@Matrix.Scale(scale,4)
for o,mat in mats.items():
    n=o.data.name;mt='Charcoal solder resist' if 'soldermask' in n else 'Ivory silkscreen' if 'silkscreen' in n else 'Cut glass-fiber board' if '_PCB' in n else 'Immersion gold' if '_pad' in n else 'Rolled flex copper'
    o.parent=None;o.matrix_world=base@mat;o.data.materials.clear();o.data.materials.append(bpy.data.materials[mt])
for ob in added:
    if ob.type!='MESH':bpy.data.objects.remove(ob,do_unlink=True)
def material(n,col,r=.42,metal=0):
    mt=bpy.data.materials.new(n);mt.use_nodes=True
    shader=mt.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*col,1)
    shader.inputs['Metallic'].default_value=metal;shader.inputs['Roughness'].default_value=r
    return mt
jade=material('Muted jade satin',(.22,.39,.325),.42)
metal=material('Tin contact finish',(.51,.55,.59),.29,.76)
head=material('Black stainless',(.15,.17,.17),.30,.72)
white=material('Ivory nylon',(.77,.79,.73),.38)
foil=material('Formed foil',(.61,.65,.64),.34,.78)
red=material('Insulated red',(.50,.023,.017));black=material('Insulated black',(.021,.024,.030))
amber=material('Sensor film',(.64,.27,.038))
liner=material('Dielectric liner',(.13,.16,.15),.58)
ink=material('Ink',(.04,.06,.06))
def part(n,mt):
    bpy.ops.wm.stl_import(filepath=str(root/'mechanical'/f'LAB-40-{n}-r1.stl'))
    o=bpy.context.object;o.name=n;o.location=org;o.data.materials.append(mt);return o
def box(n,p,size,mt,r=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=org+Vector(p));o=bpy.context.object;o.name=n
    o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mt)
    if r:
        m=o.modifiers.new('Round film edge','BEVEL');m.segments=4;m.width=r;o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def text(n,p,h,mt):
    data=bpy.data.curves.new(n,'FONT');data.body=n;data.size=h;data.align_x='CENTER';data.align_y='CENTER'
    ob=bpy.data.objects.new(n,data);s.collection.objects.link(ob);ob.location=org+Vector(p);ob.data.materials.append(mt);return ob
def line(name,pts,r,mat):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=3
    spline=data.splines.new('POLY');spline.points.add(len(pts)-1)
    for bp,p in zip(spline.points,pts):bp.co=(*p,1)
    ob=bpy.data.objects.new(name,data);s.collection.objects.link(ob);ob.location=org;ob.data.materials.append(mat);return ob
socket=part('PH-socket-body',white);socketpins=part('PH-socket-metal',metal);plug=part('PH-mated-plug',white)
screws=part('mounted-screws',head)
box('Broad face insulating liner',(0,1.5,.11),(60.2,79.25,.07),liner,.025)
bytag={};covers={}
for tag in ['Jauch','Adafruit328']:
    covers[tag]=part(tag+'-cover',jade)
    items=[part(tag+'-red-lead',red),part(tag+'-black-lead',black),part(tag+'-sensor',amber),part(tag+'-sensor-tails',amber)]
    if tag=='Jauch':
        items.append(part(tag+'-insulated-splices',black))
        for o in cells.objects:
            if o.name.startswith('BT1 ·'):
                o.matrix_world=Matrix.Translation((0,-.5,-2.30))@o.matrix_world;items.append(o)
        for x,material_ in [(-6.4,red),(6.4,black)]:
            items.append(line('Factory output from PCM',[(x,-33.7,4.8),(x,-36.9,4.75),(x,-38.4,4.7)],.59,material_))
    else:
        items.extend([box('Pouch perimeter',(0,8,4.21),(50.5,62.5,7.62),foil,.7),
        box('Pouch formed face',(0,9.3,4.45),(49.6,58.8,8.10),foil,1.08),
        box('Protected lead exit',(0,-20.65,4.30),(49.5,4.7,7.25),amber,.54),
        box('Battery label',(0,11,8.53),(34,20,.06),white,.06),
        text('PKCELL',(0,15,8.57),3.8,ink),text('LP785060   2500 mAh',(0,10.5,8.57),2.1,ink),
        text('3.7 V   /   9.25 Wh',(0,7.1,8.57),1.7,ink)])
    bytag[tag]=items
def visible(items,on):
    for o in items:o.hide_render=not on
def photo(n,aim,direct,span,w,h):
    v=Vector(direct).normalized();right=Vector((0,1,0)).cross(v).normalized()
    cam.rotation_euler=Matrix((right,v.cross(right),v)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+v*290;cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.dof.use_dof=False
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(doc/f'LAB-40-{n}-r1.jpg');bpy.ops.render.render(write_still=True)
s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=14;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
floor=bpy.data.objects['Studio floor'];floor.data.materials.clear();floor.data.materials.append(material('Neutral studio',(.21,.245,.25),.78))
for tag in bytag:
    for key,items in bytag.items():visible(items,key==tag);covers[key].hide_render=True
    screws.hide_render=True
    photo(tag+'-open',(0,-3,2),(.22,-.35,1.8),172,640,980)
    if tag=='Adafruit328':
        photo('PH-connected',(org.x-7,org.y-40.6,2.6),(.14,-.53,1.0),48,940,590)
    covers[tag].hide_render=False;screws.hide_render=False
    photo(tag+'-covered',(0,-3,2),(.22,-.35,1.8),172,640,980)
    if tag=='Jauch':
        photo('smooth-edge',(0,org.y,6),(.88,-.76,.49),155,960,620)
        covers[tag].location.z+=24;screws.location.z+=33
        photo('cover-lifted',(0,org.y,16),(.53,-1.04,.66),154,960,760)
        covers[tag].location.z-=24;screws.location.z-=33
