"""Build self-contained, millimetre-scale Blender scenes from the native R4 board export."""
from pathlib import Path
import argparse, colorsys, json, math, sys
import bpy
from mathutils import Vector, Matrix, Quaternion
P=argparse.ArgumentParser(description=__doc__)
for name in ('study','build','prior_scene'):P.add_argument(name,type=Path)
P.add_argument('size',choices=['34','40'])
args=P.parse_args(sys.argv[sys.argv.index('--')+1:])
study=args.study.resolve();build=args.build.resolve();size=args.size
panel=json.loads((study/'source/panel-envelopes-r5.json').read_text())[size]
geom=json.loads((build/f'geometry-{size}.json').read_text());parts=geom['parts'];zones=geom['zones']
shift_x,shift_y=panel['glass_shift_x'],panel['glass_shift_y'];width=panel['board_width'];height=panel['board_height'];top=192-height;mid=(top+192)/2
def loc(x,y,z):return (x-101,mid-y,z)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001;s.unit_settings.length_unit='MILLIMETERS'
def coll(name):
 c=bpy.data.collections.new(name);s.collection.children.link(c);return c
cad=coll('01 · PCB and populated lands');parts_col=coll('02 · Fixed mechanical parts');panel_col=coll('03 · Removable display and its flex');battery=coll('04 · Bonded pack and leads');studio=coll('05 · Photo studio')
root=bpy.data.objects.new('LAB Pocket assembly',None);s.collection.objects.link(root)
def relink(o,col):
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o)
def material(name,color,rough=.4,metal=0,texture=0,em=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 n=m.node_tree.nodes;links=m.node_tree.links;bs=n.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if texture:
  noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=texture;noise.inputs['Detail'].default_value=2
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.018;links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
 if em:bs.inputs['Emission Color'].default_value=(*color,1);bs.inputs['Emission Strength'].default_value=em
 return m
mask=material('Charcoal solder resist',(.021,.025,.026),.36,.23,140);fr4=material('Cut glass-fiber board',(.25,.17,.066),.56,.08,160)
ink=material('Ivory silkscreen',(.81,.83,.79),.56);gold=material('Immersion gold',(.67,.405,.13),.33,.82);tin=material('Soldered terminations',(.51,.54,.53),.28,.8)
steel=material('Stamped stainless',(.54,.56,.58),.29,.79);black=material('Molded graphite',(.012,.014,.015),.42,.06,140)
mark=material('Laser marking',(.27,.29,.28),.55);copper=material('Rolled flex copper',(.62,.32,.075),.35,.55)
amber=material('Polyimide',(.417,.16,.029),.34,.24);amber_dark=material('Coverlay',(.25,.086,.014),.43,.12)
nylon=material('Natural nylon',(.71,.65,.52),.42);glass=material('Display cover glass',(.006,.009,.013),.18,.23)
lens=material('Coated optical glass',(.014,.034,.055),.135,.52);dark=material('Lens internal baffle',(.003,.003,.004),.32)
def bevel(o,amount):
 if amount<=0:return
 m=o.modifiers.new('Edge highlights','BEVEL');m.width=amount;m.segments=3
 m=o.modifiers.new('Weighted face normals','WEIGHTED_NORMAL');m.keep_sharp=True
def attach(o,name,col,m):
 o.name=name;relink(o,col);o.parent=root
 if m:o.data.materials.append(m)
 return o
def box(name,x,y,z,w,h,d,m,col=parts_col,r=.14,edge=.04):
 r=max(.001,min(r,w*.48,h*.48));profile=[]
 for cx,cy,start in [(w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)]:
  for j in range(7):
   a=math.radians(start+90*j/6);profile.append((cx+r*math.cos(a),cy+r*math.sin(a)))
 n=len(profile);verts=[(xx,yy,zz) for zz in (-d/2,d/2) for xx,yy in profile]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=root;o.location=loc(x,y,z);me.materials.append(m);bevel(o,min(edge,d*.24,r*.6));return o
def disc(name,x,y,z,r,d,m,rotation=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=d,location=loc(x,y,z));o=attach(bpy.context.object,name,parts_col,m)
 if rotation:o.rotation_euler=rotation
 bevel(o,min(d*.20,.06));return o
def words(name,caption,x,y,z,sz,m,back=False):
 data=bpy.data.curves.new(name,'FONT');data.body=caption;data.align_x='CENTER';data.align_y='CENTER';data.size=sz
 ob=bpy.data.objects.new(name,data);parts_col.objects.link(ob);ob.parent=root;ob.location=loc(x,y,z);ob.rotation_euler.y=math.pi if back else 0;data.materials.append(m);return ob
def ribbon(name,stations,m,col,axis):
 verts=[]
 for x,y,z,w in stations:
  for side in (-1,1):verts.append(loc(x+(w*side/2 if axis=='x' else 0),y+(w*side/2 if axis=='y' else 0),z))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(stations)-1)]);me.update()
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=root;me.materials.append(m)
 solid=o.modifiers.new('Flex thickness','SOLIDIFY');solid.thickness=.10;return o

# KiCad GLB is in metres, Y-up. Blender's importer converts axes, then the root scales to mm.
bpy.ops.import_scene.gltf(filepath=str(build/f'board-{size}.glb'))
group=[o for o in s.objects if o!=root];group_set=set(group)
world_mats={o:o.matrix_world.copy() for o in group}
pcb_object=next(o for o in group if o.type=='MESH' and o.data.name.endswith('_PCB'))
xs=[(world_mats[pcb_object]@Vector(v)).x for v in pcb_object.bound_box]
scale=1 if abs(max(xs)-min(xs)-width)<.1 else 1000
assert abs((max(xs)-min(xs))*scale-width)<.1
matrix=Matrix.Translation((-101,mid,0))@Matrix.Scale(scale,4)
high_front=1.6;found=set()
for o in group:
 if o.type!='MESH':continue
 p=o;ref=''
 while p:
  if p.name in parts:ref=p.name;break
  p=p.parent
 if ref:found.add(ref)
 native=o.data.name
 o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=matrix@world_mats[o];relink(o,cad);o.name=(ref+' · ' if ref else '')+native
 if native.startswith('LAB-Pocket-S31'):
  mt=mask if 'soldermask' in native else ink if 'silkscreen' in native else fr4 if '_PCB' in native else gold if '_pad' in native else copper
  for i in range(len(o.data.materials)):o.data.materials[i]=mt
 if ref and not parts[ref]['back'] and parts[ref]['xy'][1]<top+panel['screen_pad']+panel['height']:
  high_front=max(high_front,max((matrix@world_mats[o]@Vector(v)).z for v in o.bound_box))
 if ref.startswith('LED') and int(ref[3:])<=12:
  hue=(int(ref[3:])-1)/12;mt=material(ref+' perimeter color',colorsys.hsv_to_rgb(hue,.76,.82),.30,.04,em=1.7)
  for slot in o.material_slots:
   if slot.material and slot.material.name=='mat_20':slot.link='OBJECT';slot.material=mt
 if ref.startswith('LED') and int(ref[3:])>=13 and 'Optical window' in native:
  i=int(ref[3:])-13;color=colorsys.hsv_to_rgb((.04+(i%5)*.13+(i//5)*.035)%1,.77,.85)
  mt=material(ref+' emitting die',color,.29,.02,em=1.7)
  for j in range(len(o.material_slots)):o.material_slots[j].link='OBJECT';o.material_slots[j].material=mt
for o in group:
 if o.type=='EMPTY':bpy.data.objects.remove(o,do_unlink=True)
for mt in bpy.data.materials:
 if not mt.name.startswith('mat_') or not mt.use_nodes:continue
 bs=mt.node_tree.nodes.get('Principled BSDF')
 if not bs:continue
 c=bs.inputs['Base Color'].default_value
 if max(c[:3])-min(c[:3])<.15 and .18<sum(c[:3])/3<.87:
  bs.inputs['Metallic'].default_value=.76;bs.inputs['Roughness'].default_value=.29
 elif max(c[:3])<.15:bs.inputs['Roughness'].default_value=.43;bs.inputs['Metallic'].default_value=.06
# Preserve the modeled Jauch pack label, folds, spring speakers and three-way connector from the preceding mechanical study.
with bpy.data.libraries.load(str(args.prior_scene.resolve()),link=False) as (available,loaded):
 loaded.objects=[n for n in available.objects if n.startswith(('BT1 ·','BT1 lead ·','PHR-3 ·','ADH ·','LS1 •','LS2 •','J6 ·'))]
for old in loaded.objects:
 if not old:continue
 name=old.name;pose=Matrix.LocRotScale(old.location.copy(),old.rotation_euler.to_quaternion(),old.scale.copy())
 if name.startswith(('LS1','LS2')):
  ref=name[:3];x,y=parts[ref]['xy'];sx=-18 if ref=='LS1' else 18;shift=(x-101-sx,mid-y-58.5,0);collection=parts_col
 else:shift=(0,mid-113,0);collection=battery if not name.startswith('J6 ·') else parts_col
 old.parent=root;old.matrix_parent_inverse=Matrix.Identity(4);old.matrix_basis=Matrix.Translation(shift)@pose;collection.objects.link(old)
# IC envelopes use fabrication body dimensions and real pad/terminal locations.
for ref,height_ic in {'U2':.85,'U11':.90,'U13':.75,'U14':.55,'U18':.85,'U31':.85,'U601':.55,'L4':1.0,'L601':1.8}.items():
 if ref in found:continue
 pt=parts[ref];x0,y0,x1,y1=pt['fab'];x=(x0+x1)/2;y=(y0+y1)/2;sgn=-1 if pt['back'] else 1;base=0 if pt['back'] else 1.6
 box(ref+' · molded package',x,y,base+sgn*height_ic/2,x1-x0-.08,y1-y0-.08,height_ic,black,r=.16,edge=.06)
 if ref.startswith('U'):
  disc(ref+' · index',x0+.36,y0+.36,base+sgn*(height_ic+.008),min(.16,(x1-x0)*.035),.014,mark)
 for num,xx,yy,pw,ph in pt['pads']:
  if not num or (pw>2 and ph>2):continue
  box(ref+' · lead '+num,xx,yy,base+sgn*.07,min(pw,.8),min(ph,.8),.13,tin,r=.04,edge=.01)
for ref,title,sz,z in [('U1','ESP32-S31',.89,2.57),('U2','RP2350B',1.15,2.47)]:
 x,y=parts[ref]['xy']
 # The S31 shield marking follows the package mesh, including its manufacturer's height.
 if ref=='U1':
  inst=[o for o in cad.objects if o.name.startswith('U1 ·')];bpy.context.view_layer.update()
  z=max((o.matrix_world@Vector(p)).z for o in inst for p in o.bound_box)+.013
 words(ref+' package mark',title,x,y,z,sz,mark)
for ref in ('MK1','MK2','MK3','MK4'):
 p=parts[ref];a,b,A,B=p['fab'];box(ref+' · MEMS shield',(a+A)/2,(b+B)/2,-.54,A-a-.10,B-b-.10,1.07,steel,r=.16);words(ref+' marking','70D', (a+A)/2,(b+B)/2,-1.085,.65,mark,True)
x,y=parts['SW21']['xy'];box('SW21 body',x,y,-1.1,4.8,8.6,2.20,steel);box('SW21 slide',x+2.1,y-.7,-1.40,2.7,2.6,1.8,black)
x,y=parts['J5']['xy'];box('Audio jack body',x+7.6,y,-2.17,15.2,6.0,4.32,black,r=.45,edge=.12)
bpy.ops.mesh.primitive_torus_add(major_radius=1.95,minor_radius=.36,major_segments=64,minor_segments=16,location=loc(x-.66,y,-2.46),rotation=(0,math.pi/2,0));attach(bpy.context.object,'TRRS rim',parts_col,steel)
disc('TRRS bore',x-.5,y,-2.46,1.72,.24,dark,(0,math.pi/2,0))
# FPC latch and pins follow the front fabrication envelopes of their actual sockets.
for ref in ('J501','J601'):
 pt=parts[ref];a,b,A,B=pt['fab'];xx=(a+A)/2;yy=(b+B)/2;w=A-a;h=B-b
 H=2 if ref=='J501' else 1.78
 box(ref+' housing',xx,yy,1.6+H*.44,w,h,H*.88,nylon,r=.18)
 if ref=='J501':box(ref+' latch',a+w*.32,yy,1.6+H*.84,w*.50,h-.8,H*.32,black)
 else:box(ref+' latch',xx,b+h*.32,1.6+H*.84,w-1.0,h*.50,H*.32,black)
 for num,x,y,pw,ph in pt['pads']:
  if num.isdecimal():box(ref+' contact '+num,x,y,1.73,min(pw,.85),min(ph,.85),.21,tin,r=.045,edge=.015)
# Camera head and folded flex stay on the device in both display states.
def zone(prefix):return next(v for n,v in zones.items() if n.startswith(prefix))
a,b,A,B=zone('Seeed optical head');cx=(a+A)/2;cy=(b+B)/2
a,b,A,B=zone('Seeed camera terminal');sx=(a+A)/2;tangent=sx-2;mx=parts['J501']['xy'][0]+5.70
box('OV5640 sensor substrate',cx,cy,-.29,8.5,8.5,.55,amber_dark,r=.22)
box('OV5640 autofocus housing',cx,cy,-1.62,8.1,8.1,2.45,black,r=.42,edge=.14)
disc('AF barrel',cx,cy,-3.67,3.26,1.76,black);disc('Barrel shoulder',cx,cy,-4.72,3.01,.45,black);disc('Lens face',cx,cy,-5.09,2.78,.51,lens);disc('Lens pupil',cx,cy,-5.25,1.13,.035,dark)
outer=material('AF front element',(.16,.27,.34),.08,.10);optics=outer.node_tree.nodes['Principled BSDF'];optics.inputs['Transmission Weight'].default_value=.68;optics.inputs['IOR'].default_value=1.52
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=20,location=loc(cx,cy,-5.23));crown=attach(bpy.context.object,'AF coated front element',parts_col,outer);crown.scale=(2.35,2.35,.16)
for face_poly in crown.data.polygons:face_poly.use_smooth=True
stations=[(cx,cy,-.20,6),(tangent,cy,-.20,6)]
for i in range(1,25):
 t=math.pi*i/24;stations.append((tangent+1.5*math.sin(t),cy,1.30-1.5*math.cos(t),6))
stations.extend([(mx+8,cy,2.80,6),(mx+5.5,cy,2.80,12.5),(mx-1,cy,2.80,12.5)])
ribbon('Seeed camera FPC',stations,amber,parts_col,'y')
for sign in (-1,1):
 ribbon('Flex edge',[(x,y+sign*(w/2-.25),z+(.07 if z>1 else -.07),.10) for x,y,z,w in stations],copper,parts_col,'y')
# Display geometry comes from the individual panel drawings. Mechanical clearance is a fit assumption.
gx=101-panel['width']/2+shift_x;gy=top+panel['screen_pad']+shift_y;W=panel['width'];H=panel['height'];D=panel['thickness'];pw=panel['active']
base=max(4.75,high_front+.35);face=base+D;assert 3<base<9
box('LCD aluminum back',101+shift_x,gy+H/2,base+D*.28,W-.20,H-.20,D*.56,steel,panel_col,r=.38,edge=.1)
box('LCD black border and cover glass',101+shift_x,gy+H/2,base+D*.75,W,H,D*.50,glass,panel_col,r=.40,edge=.08)
app_image=next((i for i in bpy.data.images if i.name.startswith('color-synth.png')),None)
if not app_image:
 with bpy.data.libraries.load(str(args.prior_scene.resolve()),link=False) as (available,loaded):loaded.images=[n for n in available.images if n=='color-synth.png']
 app_image=loaded.images[0]
display=material('LCD · color synth demonstration',(.011,.015,.019),.22,.05);nt=display.node_tree;bs=nt.nodes['Principled BSDF'];tex=nt.nodes.new('ShaderNodeTexImage');tex.image=app_image;tex.interpolation='Linear';nt.links.new(tex.outputs['Color'],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=1.05;bs.inputs['Specular IOR Level'].default_value=.105
bpy.ops.mesh.primitive_plane_add(size=pw,location=loc(gx+panel['active_left']+pw/2,gy+panel['active_top']+pw/2,face+.012));attach(bpy.context.object,'LCD active image',panel_col,display)
fx=gx+panel['tongue_center_x'];j=parts['J601']['xy'];fy=gy+H
p=[(fx,fy-4,base+.24,20.5),(fx,fy,base+.24,20.5)]
for i in range(1,25):
 t=math.pi*i/24;p.append((fx,fy+1.5*math.sin(t),base+.24-1.5*(1-math.cos(t)),20.5))
p.extend([(fx,j[1]+5,2.62,20.5),(j[0],j[1]+2,2.62,20.5)])
ribbon('LCD folded FPC',p,amber,panel_col,'x')
# Carrier mesh is an exact copy of the printable body in assembly coordinates.
mount=coll('06 · Integrated squiggle carrier')
fit=json.loads((study/'validation/nominal-fit-r5.json').read_text())[size]
origin_x,origin_y=fit['xy_center_kicad']
bpy.ops.wm.stl_import(filepath=str(study/'source'/f'LAB-S31-{size}-carrier-mounted-r5.stl'))
carrier=bpy.context.object
coral=material('Satin coral molded trim',(.65,.182,.125),.38,.025,155)
attach(carrier,'Integrated squiggle · PCB catches and LCD carrier',mount,coral)
carrier.location=loc(origin_x,origin_y,0)
# Two service tapes bridge the shell and upper lands, beneath the panel.
polyimide=material('Service tape · amber polyimide',(.40,.205,.042),.32,.20)
for edge,side,local_y in fit['tape_lands']:
    end=edge+side*1.60;start=edge-side*5.5
    ribbon('Upper slide retaining tape',[(origin_x+start,origin_y-local_y,base-.035,4.0),
           (origin_x+edge,origin_y-local_y,base-.035,4.0),(origin_x+edge+side*.40,origin_y-local_y,base-.095,4.0),
           (origin_x+end,origin_y-local_y,base-.095,4.0)],polyimide,mount,'y')
s['carrier_centre_y']=mid-origin_y
s['carrier_face_z']=fit['top_z']
s['panel_code']=size
# GPS envelope top on the rear. Add legible scale-correct identification to its can.
x,y=parts['U701']['xy'];gps_mesh=next(o for o in cad.objects if o.name.startswith('U701 ·'))
shield_face=min((gps_mesh.matrix_world@Vector(p)).z for p in gps_mesh.bound_box)-.012
etch=material('Shield engraving',(.085,.085,.077),.45,.22)
words('GPS shield identifier','Quectel',x,y+.6,shield_face,1.26,etch,True);words('GPS module code','L96-M33',x,y+2.3,shield_face,.83,etch,True)
# Flat studio floor; camera poses and board flip are chosen per photograph.
floor_mat=material('Warm grey studio paper',(.40,.395,.374),.82,0,23)
bpy.ops.mesh.primitive_plane_add(size=2400,location=(0,0,-8.08));floor=bpy.context.object;floor.name='Studio floor';relink(floor,studio);floor.data.materials.append(floor_mat)
def area(name,xyz,energy,span,tint,size_y):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=tint;d.shape='RECTANGLE';d.size=span;d.size_y=size_y
 o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=xyz;o.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
area('Key · broad softbox',(-100,-72,170),460000,125,(1,.94,.85),165)
area('Fill · cool bounce',(115,35,110),210000,105,(.82,.89,1),160)
area('Rim · strip',(-45,128,83),225000,95,(1,.97,.89),29)
world=bpy.data.worlds.new('Neutral studio');world.use_nodes=True;bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.68,.72,.76,1);bg.inputs[1].default_value=.26;s.world=world
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.adaptive_threshold=.045;s.cycles.use_denoising=True;s.cycles.max_bounces=5
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
d=bpy.data.cameras.new('Review optics');cam=bpy.data.objects.new('Review camera',d);studio.objects.link(cam);s.camera=cam
aim=Vector((0,0,1));back=Vector((.64,-.78,1.55)).normalized()
right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right).normalized()
cam.rotation_euler=(Matrix((right,up,back)).transposed().to_quaternion()@Quaternion(Vector((0,0,1)),math.radians(-13))).to_euler()
cam.data.type='PERSP';cam.data.lens=72;cam.data.sensor_width=36;cam.data.clip_end=1500;cam.location=aim+back*(183*72/36)
s.render.resolution_x=1240;s.render.resolution_y=1400;s.render.resolution_percentage=100
for screen in bpy.data.screens:
 for area_view in screen.areas:
  if area_view.type=='VIEW_3D':
   area_view.spaces.active.region_3d.view_perspective='CAMERA';area_view.spaces.active.clip_end=2000
s['panel_top_z_mm']=face;s['glass_bottom_y_mm']=fy;s['board_mid_y_mm']=mid;s['board_height_mm']=height
s['capacitor_bank_xy']=list(parts['C21']['xy']);s['lens_xy']=[cx,cy]
s['note']='Fold and display spacing are nominal mechanical envelopes. The color-synth image is illustrative.'
bpy.context.view_layer.update()
pack_obj=next(o for o in battery.objects if o.name.startswith('BT1 · formed laminate pouch'))
assert abs(pack_obj.matrix_world.translation.z+4.1)<.05
for rf in ('LS1','LS2'):
 body=next(o for o in parts_col.objects if o.name.startswith(rf+' • PUI speaker shell'))
 assert (body.matrix_world.translation-Vector(loc(*parts[rf]['xy'],-1.62))).length<.05
s.render.threads_mode='FIXED';s.render.threads=12;bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(study/'blender'/f'LAB-Pocket-S31-{size}-r5.blend'),compress=True)
print('SCENE READY',size,'glass underside from PCB face',base-1.6,'SiP highest front z',high_front,'mesh-bearing refs',len(found))
