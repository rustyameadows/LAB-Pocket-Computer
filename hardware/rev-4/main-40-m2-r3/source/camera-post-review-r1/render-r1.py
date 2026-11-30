"""Blender photo views. Arguments: KiCad-export work directory, project repository."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
work,repo=(Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:])
parts=json.loads((work/'geom.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
def mat(name,rgb,metal=0,rough=.4):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
 return m
mask=mat('Charcoal solder resist',(.028,.049,.045),.27,.4);core=mat('FR4 core',(.31,.21,.093),.05,.52);ink=mat('Silk',(.77,.80,.73),0,.5);gold=mat('ENIG',(.65,.38,.11),.78,.27)
black=mat('Graphite molding',(.025,.026,.026),.09,.39);dark=mat('Black ZIF latch',(.038,.04,.038),.15,.34);nylon=mat('Natural LCP housing',(.69,.63,.49),.08,.42);tin=mat('Contact tin',(.57,.59,.59),.84,.24);steel=mat('Stainless shield',(.50,.53,.54),.81,.33)
flex=mat('Polyimide',(.53,.20,.045),.25,.35);flexedge=mat('Flex coverlay margin',(.63,.37,.105),.38,.34);lens=mat('Lens coating',(.032,.064,.098),.48,.14);copper=mat('Terminal copper',(.55,.28,.09),.71,.3)
def pos(x,y,z):return Vector((x-101,78.8-y,z))
def setmat(o,m):
 o.data.materials.clear();o.data.materials.append(m)
def bevel(o,r):
 if r>0:
  mod=o.modifiers.new('Manufactured edges','BEVEL');mod.width=r;mod.segments=3
  n=o.modifiers.new('Normals','WEIGHTED_NORMAL')
def block(n,x,y,z,w,h,d,m,r=.05):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos(x,y,z));o=bpy.context.object;o.name=n;o.dimensions=(w,h,d)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);setmat(o,m);bevel(o,min(r,min(w,h,d)/3));return o
def cyl(n,x,y,z,r,d,m):
 bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=r,depth=d,location=pos(x,y,z));o=bpy.context.object;o.name=n;setmat(o,m);bevel(o,min(.055,d*.10));return o
bpy.ops.import_scene.gltf(filepath=str(work/'host-r3.glb'))
objs=list(s.objects);original={o:o.matrix_world.copy() for o in objs};found=set()
for o in objs:
 if o.type!='MESH':continue
 a=o;ref=''
 while a:
  if a.name in parts:ref=a.name;break
  a=a.parent
 o.parent=None;o.matrix_world=Matrix.Scale(1000,4)@original[o]
 if ref:found.add(ref);o['ref']=ref
 name=o.data.name
 if name.startswith('LAB-40-M2-r3'):
  setmat(o,mask if 'soldermask' in name else ink if 'silkscreen' in name else core if '_PCB' in name else gold)
for o in objs:
 if o.type=='EMPTY':bpy.data.objects.remove(o,do_unlink=True)
for m in bpy.data.materials:
 if not m.name.startswith('mat_') or not m.use_nodes:continue
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs:
  c=bs.inputs['Base Color'].default_value
  if max(c[:3])-min(c[:3])<.15 and .18<sum(c[:3])/3<.87:bs.inputs['Metallic'].default_value=.73;bs.inputs['Roughness'].default_value=.29
# The donor speaker parts are carried over at the current R3 footprint centers.
donor=repo/'hardware/rev-4/s31-r5/blender/LAB-Pocket-S31-40-r5.blend'
with bpy.data.libraries.load(str(donor),link=False) as (available,loaded):
 loaded.objects=[n for n in available.objects if n.startswith(('LS1 •','LS2 •'))]
for ref in ('LS1','LS2'):
 group=[o for o in loaded.objects if o and o.name.startswith(ref+' •')];base=next(o for o in group if 'PUI speaker shell' in o.name);orig=base.location.copy();target=pos(*parts[ref]['xy'],orig.z)
 for o in group:
  basis=o.matrix_basis.copy();o.parent=None;o.matrix_world=Matrix.Translation(target-orig)@basis;s.collection.objects.link(o)
 found.add(ref)
# The post is already in the actual KiCad export, including the collar that enters the PCB.
assert {'H901','H902','H41','H42','H43'}<=found
def bounds(ref):
 a,b,A,B=parts[ref]['fab'];return (a+A)/2,(b+B)/2,A-a,B-b
for ref in ['J501','J601']:
 if ref in found:continue
 x,y,w,h=bounds(ref);H=2 if ref=='J501' else 1.78
 block(ref+' housing',x,y,1.60+.5*H,w-.18,h-.13,H,nylon,.11)
 sign=-1 if ref=='J501' else 1
 block(ref+' latch',x,y+sign*(h/2-1.03),1.60+H-.18,w-.67,1.92,.42,dark,.12)
 block(ref+' latch nose',x,y+sign*(h/2-.13),1.60+H-.39,w-.82,.48,.48,dark,.07)
 for row in parts[ref]['pads']:
  pin,px,py,pw,ph=row
  if pin and pin.isdigit():block(ref+' terminal '+pin,px,py,1.69,min(.29,pw) if int(pin)<= (24 if ref=='J501' else 40) else pw*.70,ph*.93,.18,tin,.03)
 found.add(ref)
# The flex passes through the existing slot and follows the installed R2/R3 camera centerline.
stations=[(68.235,-.20,6.0),(43.235,-.20,6.0)]
for i in range(1,33):
 t=i*math.pi/32;stations.append((43.235-1.5*math.sin(t),1.30-1.5*math.cos(t),6.0))
mouth=parts['J501']['xy'][1]-5.70
stations += [(mouth-8,2.80,6.0),(mouth-5.5,2.80,12.5),(mouth+.80,2.80,12.5)]
def ribbon(name,stations,m,width=None,offset=0):
 verts=[]
 for y,z,w in stations:
  for sg in [-1,1]:verts.append(pos(101+sg*(width or w)/2+offset*(w/2-.24),y,z))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(stations)-1)]);o=bpy.data.objects.new(name,me);s.collection.objects.link(o);me.materials.append(m);mod=o.modifiers.new('Flex thickness','SOLIDIFY');mod.thickness=.07
ribbon('Seeed autofocus flex',stations,flex)
for side in [-1,1]:ribbon('Coverlay edge',[(y,z+(.045 if z>1 else -.045),w) for y,z,w in stations],flexedge,.11,side)
cx,cy=101,68.235
block('Optical substrate',cx,cy,-.29,8.5,8.5,.55,flex,.15);block('Optical actuator',cx,cy,-1.62,8.1,8.1,2.45,black,.28)
for name,z,r,h,m in [('AF barrel',-3.66,3.26,1.76,black),('Lens rim',-4.72,3.01,.45,dark),('Lens glass',-5.08,2.77,.50,lens),('Internal pupil',-5.34,1.29,.06,black)]:
 cyl(name,cx,cy,z,r,h,m)
# The dome catches the studio reflection on the optical stack.
bpy.ops.mesh.primitive_uv_sphere_add(segments=60,ring_count=24,location=pos(cx,cy,-5.33))
dome=bpy.context.object;dome.name='Curved optical front element';dome.scale=(2.38,2.38,.22)
coat=mat('Coated front element',(.038,.069,.086),.15,.105)
bs=coat.node_tree.nodes.get('Principled BSDF');bs.inputs['Transmission Weight'].default_value=.76;bs.inputs['IOR'].default_value=1.51
setmat(dome,coat)
for face in dome.data.polygons:face.use_smooth=True
# Missing STEP bodies for surrounding packages use their placed fabrication outlines.
for ref in sorted(parts):
 if ref in found or ref.startswith('TP') or not parts[ref]['fab']:continue
 x,y,w,h=bounds(ref);back=parts[ref]['rear'];base=0 if back else 1.6;sg=-1 if back else 1
 def skin(name,delta,width,height,heightz,m,offset=0):return block(ref+name,x,y+offset,base+sg*delta,width,height,heightz,m)
 if ref in ('J4','J3'):
  height=2.8 if ref=='J4' else 1.42
  skin(' molded card guides',height*.38,w-.18,h-.18,height*.76,black)
  skin(' stamped shield',height-.11,w-.20,h-.32,.22,steel)
  for dx in (-1,1):
   for t in (.21,.40):
    block(ref+' stamped tang',x+dx*w*.34,y+sg*h*(t-.3),base+sg*(height+.025),1.07,h*.16,.05,dark)
 elif ref=='J5':
  skin(' jack housing',2.09,w-.1,h-.11,4.18,black)
 elif ref=='SW21':
  skin(' switch shell',.80,w,h,1.6,steel);skin(' slide',1.12,2.4,3.1,1.7,dark,-2.0)
 elif ref.startswith('MK'):skin(' mic shield',.55,w-.11,h-.11,1.1,steel)
 else:
  height=1.3 if ref.startswith('L') else .83
  skin(' package',height/2,w-.08,h-.08,height,dark)
# Studio. Both cameras use board top as image up and the same scale for either face.
s.render.engine='CYCLES';s.cycles.samples=22;s.cycles.use_denoising=True;s.cycles.transparent_max_bounces=4
s.render.threads_mode='FIXED';s.render.threads=14;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('Soft box studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.82,.85,.87,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.48
def light(pt,power,size):
 data=bpy.data.lights.new('Softbox','AREA');data.energy=power;data.shape='DISK';data.size=size;o=bpy.data.objects.new('Softbox',data);s.collection.objects.link(o);o.location=pt
 o.rotation_euler=(Vector((0,5,0))-o.location).to_track_quat('-Z','Y').to_euler()
for z in (-1,1):
 for x,y,zabs,power,size in [(-38,35,51,32000,42),(48,-12,40,21100,50),(5,72,25,15000,28)]:light((x,y,z*zabs),power,size)
data=bpy.data.cameras.new('Inspection');cam=bpy.data.objects.new('Inspection',data);s.collection.objects.link(cam);s.camera=cam;data.type='ORTHO';data.clip_end=1000
def project(world):
 v=world_to_camera_view(s,cam,Vector(world));return [v.x*s.render.resolution_x,(1-v.y)*s.render.resolution_y]
anchor={}
for label,side,full in [('front',1,False),('rear',-1,False),('front-context',1,True),('rear-context',-1,True)]:
 s.render.resolution_x,s.render.resolution_y=(1024,864) if not full else (500,850)
 direction=Vector((.075*side,-.29 if not full else -.04,side)).normalized()
 right=Vector((0,1,0)).cross(direction).normalized();up=direction.cross(right).normalized()
 aim=pos(101,78.8 if not full else 110.12,.75);cam.location=aim+direction*230
 cam.rotation_euler=Matrix((right,up,direction)).transposed().to_quaternion().to_euler();data.ortho_scale=53.0 if not full else 178
 bpy.context.view_layer.update()
 anchor[label]={}
 for k,v in {'center':pos(101,78.8,-2 if side==-1 else 3.62),'optics':pos(101,68.235,-5.3),'socket':pos(103.2,78.9,3.6)}.items():anchor[label][k]=project(v)
 ring_r=1.5 if side==1 else 2.7
 ring_z=3.63 if side==1 else -2.0
 anchor[label]['ring']=[project(pos(101+ring_r*math.cos(i*math.tau/120),78.8+ring_r*math.sin(i*math.tau/120),ring_z)) for i in range(121)]
 s.render.filepath=str(work/(label+'.png'));bpy.ops.render.render(write_still=True)
(work/'anchors.json').write_text(json.dumps(anchor,indent=2))
