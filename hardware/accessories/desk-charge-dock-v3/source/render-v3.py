"""Run in the existing LAB-40-installed-v4.blend scene. Pass the fit build directory as last argument."""
from pathlib import Path
import bpy, sys, math, re, csv
from mathutils import Matrix,Vector
r=Path(__file__).resolve().parents[1]; rev=r.parents[1]/'rev-4'
tmp=Path(sys.argv[-1]).resolve();s=bpy.context.scene
T=Matrix.Translation
pose=T((0,-5,16))@Matrix.Rotation(math.radians(-12),4,'X')
old_to_pose=pose@Matrix(((-1,0,0,0),(0,0,1,.8),(0,1,0,81.8825),(0,0,0,1)))
k_to_pose=pose@Matrix(((1,0,0,-101),(0,0,-1,.8),(0,1,0,192),(0,0,0,1)))@Matrix.Scale(1000*s.unit_settings.scale_length,4)
def mat(n,color,rough=.42,metal=0):
 v=bpy.data.materials.new(n);v.diffuse_color=(*color,1);v.use_nodes=True;p=v.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return v
ivory=mat('Warm limestone polymer',(.58,.61,.55),.4); jade=mat('Moss shell',(.23,.37,.30))
gold=mat('Dock contact gold',(.92,.55,.13),.23,.81);tin=mat('Connector shield',(.63,.68,.7),.27,.85)
dark=mat('Receptacle polymer',(.019,.027,.03),.47);pcb=mat('Dock contact carrier',(.035,.08,.065))
mask=mat('Graphite solder mask',(.021,.031,.033),.36);cut=mat('Laminate edge',(.31,.22,.095),.59)
ink=mat('Board silkscreen',(.87,.83,.72)); floor=mat('Muted blue studio',(.081,.115,.141),.81)
device=[];old={}
for o in list(s.objects):
 if o.type not in {'MESH','CURVE','FONT'}:continue
 group=o.users_collection[0].name
 if group[:2] in ('01','02','03','08') and not o.hide_render and not o.name.startswith(('LAB-Pocket-','R901 ·')):
  old[o]=o.matrix_world.copy()
 else:o.hide_render=True
# Offsets come from the native release for component bodies moved since the shared mechanical scene.
shifts={}
if (tmp/'shifts.csv').exists():
 for a in csv.DictReader((tmp/'shifts.csv').open()):shifts[a['ref']]=(float(a['dx']),float(a['dy']))
for o,mtx in old.items():
 ref=re.match(r'^([A-Z]+\d+)(?: |·|•)',o.name)
 dx,dy=shifts.get(ref[1] if ref else '',(0,0))
 o.parent=None;o.matrix_world=old_to_pose@T((-dx,-dy,0))@mtx;device.append(o)
def glb(path):
 was=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));obs=set(bpy.data.objects)-was
 matrices={o:o.matrix_world.copy() for o in obs if o.type=='MESH'}
 for o,m in matrices.items():
  n=o.data.name.lower()
  mt=mask if 'soldermask' in n else ink if 'silkscreen' in n else gold if '_pad' in n else cut
  o.parent=None;o.matrix_world=k_to_pose@m;o.data.materials.clear();o.data.materials.append(mt);device.append(o)
 for o in obs:
  if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
glb(tmp/'locked-board.glb')
def stl(path,mt,transform=None):
 bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.materials.append(mt)
 if transform is not None:o.matrix_world=transform
 return o
shell_to_pose=pose@Matrix(((-1,0,0,0),(0,0,1,.8),(0,1,0,69),(0,0,0,1)))
for n,m in [('Jauch-cover',jade),('mounted-screws',tin)]:
 device.append(stl(rev/'battery-shell-r1/mechanical'/('LAB-40-'+n+'-r1.stl'),m,shell_to_pose))
body=stl(r/'mechanical/LAB-40-desk-dock-fit-body-v3.stl',ivory)
# A submillimeter molded edge break in the render.
b=body.modifiers.new('Edge break','BEVEL');b.width=.18;b.segments=3;body.modifiers.new('Shading','WEIGHTED_NORMAL')
strip=stl(tmp/'strip.stl',pcb);free=stl(tmp/'leaves-free.stl',gold);seated=stl(tmp/'leaves-seated.stl',gold)
pads=stl(tmp/'pads.stl',gold);device.append(pads)
def box(n,pt,size,material,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pt);o=bpy.context.object;o.name=n;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material)
 if bevel:
  f=o.modifiers.new('Edge','BEVEL');f.width=bevel;f.segments=5;o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
# Connector appearance in the rear cutout; electronics envelope only.
box('Recessed port shield',(0,37.24,4.65),(9.1,2.45,3.55),tin,.83)
box('Port opening',(0,38.42,4.65),(8.37,.36,2.91),dark,.35)
box('Receptacle tongue',(0,38.58,4.65),(5.9,.33,.55),pcb,.14)
def cable():
 pts=[(0,40,4.6),(0,48,4.6),(0,58,4.2),(2,68,2.3),(15,85,2.0),(50,104,2)]
 data=bpy.data.curves.new('USB lead','CURVE');data.dimensions='3D';data.bevel_depth=1.65;data.bevel_resolution=4
 sp=data.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
 for bp,p in zip(sp.bezier_points,pts):bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
 o=bpy.data.objects.new('USB power lead',data);s.collection.objects.link(o);o.data.materials.append(dark)
 return [o,box('Cable plug',(0,44.9,4.65),(10.4,12.5,5.85),dark,1.5)]
cord=cable()
for o in s.objects:
 if o.type in ('CAMERA','LIGHT'):o.hide_render=True
box('Desktop',(0,0,-1.01),(2000,2000,2),floor)
def area(n,p,energy,size,color):
 data=bpy.data.lights.new(n,'AREA');data.energy=energy;data.shape='DISK';data.size=size;data.color=color
 o=bpy.data.objects.new(n,data);s.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,53))-o.location).to_track_quat('-Z','Y').to_euler()
area('Softbox',(-115,-150,225),620000,145,(1,.92,.83));area('Fill',(120,-95,125),360000,140,(.78,.87,1));area('Edge',(25,130,205),620000,100,(.84,1,.98))
world=bpy.data.worlds.new('Daylight');s.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.36,.40,.42,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.38
camera=bpy.data.cameras.new('Product camera');co=bpy.data.objects.new('Product camera',camera);s.collection.objects.link(co);s.camera=co;camera.type='ORTHO';camera.clip_end=1700
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=12;s.render.resolution_percentage=100;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
def photo(n,aim,direction,scale,w,h):
 vec=Vector(direction).normalized();co.location=Vector(aim)+vec*330;co.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler();camera.ortho_scale=scale
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=str(r/'review'/('LAB-40-dock-'+n+'-v3.jpg'));bpy.ops.render.render(write_still=True)
free.hide_render=True
photo('installed',(0,3,85),(.58,-1.9,.67),215,960,1050)
for o in cord:o.hide_render=True
photo('rear',(0,8,86),(-.85,1.6,.63),228,900,940)
photo('rear-detail',(0,2,24),(-.85,1.6,.63),126,1100,700)
for o in device:o.hide_render=True
seated.hide_render=True;free.hide_render=False
photo('empty',(0,1,9),(.65,1.5,1.15),126,1050,680)

# Lift the complete device along its insertion axis to expose the board lands.
lift=pose@T((0,0,21))@pose.inverted()
for o in device:
 o.hide_render=False;o.matrix_world=lift@o.matrix_world
photo('lands',(0,0,51),(0,-1,.21256),92,1100,690)
