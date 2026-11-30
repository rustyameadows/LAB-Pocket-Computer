"""Blender --background --python render-r1.py -- REPO R4_NATIVE_EXPORT V4_DOCK_STL V4_CONTACT_DIR OUTPUT_DIR"""
from pathlib import Path
import json,math,sys
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view

repo,native,dock_file,contacts,dest=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
spec=json.loads(Path(__file__).with_name('placement-r1.json').read_text())
# Use the active board's native KiCad GLB and identical supplemental bodies to its published review.
baseline=repo/'hardware/rev-4/main-40-m2-r3/source/camera-post-review-r1/render-r1.py'
prelude=baseline.read_text().split('# Studio.')[0].split('parts=json.loads',1)[1]
prelude=('parts=json.loads'+prelude).replace('host-r3.glb','host-r4.glb').replace('LAB-40-M2-r3','LAB-40-solid-posts-r4')
work=native
exec(compile(prelude,str(baseline),'exec'))
T=Matrix.Translation
def stl(name,path,mt,transform):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.name=name
    o.matrix_world=transform;setmat(o,mt)
    o.data.set_sharp_from_angle(angle=math.radians(36))
    for f in o.data.polygons:f.use_smooth=True
    return o
def rear(u,h,d):
    return Vector((-u,h-113.2,-d))
def disc(name,u,h,d,r,depth,mt):
    bpy.ops.mesh.primitive_cylinder_add(vertices=112,radius=r,depth=depth,location=rear(u,h,d))
    o=bpy.context.object;o.name=name;setmat(o,mt)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    bevel(o,min(depth*.20,.065))
    return o
def wire(name,pts,r,mt):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=16;c.bevel_resolution=4;c.bevel_depth=r;c.use_fill_caps=True
    sp=c.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for a,p in zip(sp.bezier_points,pts):
        a.co=rear(*p);a.handle_left_type='AUTO';a.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c);s.collection.objects.link(o);o.data.materials.append(mt)
    return o
def smd(name,u,h,d,w,l,t,mt,edge):
    return block(name,101-u,192-h,-d,w,l,t,mt,edge)
sage=mat('Dunes | mint matte polymer',(.25,.48,.38),0,.48)
tray=mat('Cartridge base | shaded mint',(.15,.29,.24),0,.48)
foot=mat('Pill feet | burnt coral',(.59,.23,.16),0,.66)
pack=repo/'hardware/rev-4/MAIN-4in/mechanical'
pack_reg=T((0,-44.2,0))@Matrix.Rotation(math.pi,4,'Y')
for name,file,m in [('R4 base','jauch-contact-base',tray),('R4 standard Dunes','standard-dunes-lid',sage)]:
    stl(name,pack/(file+'-r4.stl'),m,pack_reg)
for y in (44.2,-45.4):
    stl('R10 foot',pack/'rounded-pill-foot-r4.stl',foot,pack_reg@T((0,y,10.86)))
# The Sony tape, stamped can and dark SKK-PSR face follow page 9 of the drawing.
u,h=spec['rear_center_x_from_board_midline_mm'],spec['center_above_bottom_mm']
tape=mat('Adhesive tape edge',(.18,.18,.14),0,.62)
can=mat('Nickel-plated can',(.55,.57,.58),.87,.29)
cap=mat('Charcoal facing',(.043,.047,.050),0,.78)
red=mat('Red wire jacket',(.55,.023,.020),0,.37)
blue=mat('Blue wire jacket',(.018,.094,.38),0,.40)
solder=mat('Solder meniscus',(.55,.57,.59),.85,.27)
disc('Factory adhesive',u,h,.075,3.50,.15,tape)
disc('Motor stamped body',u,h,1.20,3.94,2.10,can)
disc('Motor rolled seam',u,h,1.94,4.0,.29,can)
disc('Motor black external face',u,h,2.35,3.375,.20,cap)
# The fixed termination, trimmed jacket and stripped fillet are separate.
smd('Terminal flex',u+4.87,h,.32,4.28,2.82,.25,flex,.16)
smd('Wire attachment',u+5.25,h,.52,2.65,2.40,.38,black,.14)
for index,((px,ph),m) in enumerate(zip(spec['termination_centers_rear_x_h_mm'],[red,blue])):
    sign=1 if index==0 else -1
    pts=[(u+5.20,h+.56*sign,.54),(u+6.8,h+.59*sign,.50),
         (u+8.1,h+.76*sign,.47),(px-.34,ph,.27)]
    wire('Trimmed insulated lead',pts,.235,m)
    wire('Tinned conductor',[(px-.42,ph,.27),(px,ph,.22),(px+.35,ph,.19)],.115,solder)
    smd('Proposed motor solder land',px,ph,.034,1.80,1.05,.068,gold,.08)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=14,location=rear(px+.12,ph,.102))
    joint=bpy.context.object;joint.name='Solder fillet';joint.scale=(.63,.40,.17);setmat(joint,solder)
    for p in joint.data.polygons:p.use_smooth=True
# Display is visible only at its perimeter in the rear three-quarter view.
carrier=stl('R4 display carrier',pack/'screen-carrier-installed-r4.stl',black,
            Matrix(((1,0,0,-101),(0,-1,0,78.8),(0,0,1,0),(0,0,0,1))))
block('Adafruit 5795 panel rim',101,70.31,5.48,74.83,78.98,1.46,dark,.28)
# Repose native KiCad GLB coordinates into the actual stand coordinate system.
pose=T((0,-5,16))@Matrix.Rotation(math.radians(-12),4,'X')
native_to_pose=pose@Matrix(((1,0,0,0),(0,0,-1,.8),(0,1,0,113.2),(0,0,0,1)))
bpy.context.view_layer.update()
device=[o for o in s.objects if o.type in ('MESH','CURVE','FONT')]
placed={o:o.matrix_world.copy() for o in device}
for o,v in placed.items():o.matrix_world=native_to_pose@v
ivory=mat('Dock | limestone',(.62,.65,.59),0,.48)
dockitems=[stl('V4 dock body',dock_file,ivory,Matrix.Identity(4))]
for file,m in [('leaves-seated',gold),('strip',mask)]:dockitems.append(stl(file,contacts/(file+'.stl'),m,Matrix.Identity(4)))
# Recessed dock USB-C, shown as in the published V3/V4 exterior renders.
def world_box(name,center,dimensions,material,r):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);setmat(o,material);bevel(o,r);return o
for label,center,dims,mt,r in [('Shell',(0,37.24,4.65),(9.1,2.45,3.55),steel,.81),('Opening',(0,38.42,4.65),(8.37,.36,2.91),dark,.16),('Tongue',(0,38.58,4.65),(5.9,.33,.55),mask,.12)]:
    dockitems.append(world_box('Dock port '+label,center,dims,mt,r))
desk=mat('Matte blue grey studio',(.16,.19,.205),0,.85)
floor=world_box('Desk',(0,0,-1.01),(3000,3000,2),desk,0)
# The rear view is nearly level with the rail. A curved sweep keeps the studio seamless.
profile=[(-90,0)]
for i in range(1,49):
    theta=math.pi*i/96
    profile.append((-90-100*math.sin(theta),100-100*math.cos(theta)))
profile.append((-190,600))
verts=[(xx,yy,zz-.012) for yy,zz in profile for xx in (-1000,1000)]
mesh=bpy.data.meshes.new('Studio sweep');mesh.from_pydata(verts,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(profile)-1)])
sweep=bpy.data.objects.new('Studio sweep',mesh);s.collection.objects.link(sweep);setmat(sweep,desk)
for p in mesh.polygons:p.use_smooth=True
def area(name,position,target,power,size,color,size_y=None):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color;d.size=size
    if size_y:d.shape='RECTANGLE';d.size_y=size_y
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=position
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-92,128,155),(0,0,76),215000,110,(1,.96,.89),160)
area('Silver edge',(108,44,100),(0,0,64),167000,44,(.81,.89,1),130)
area('Upper rim',(-10,-115,195),(0,0,88),270000,110,(.86,1,.93))
area('Low soft strip',(45,78,28),(20,4,29),8700,13,(1,.94,.85),63)
s.world=bpy.data.worlds.new('Studio environment');s.world.use_nodes=True
wb=s.world.node_tree.nodes.get('Background');wb.inputs[0].default_value=(.55,.62,.65,1);wb.inputs[1].default_value=.38
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.cycles.max_bounces=5
s.render.threads_mode='FIXED';s.render.threads=12;s.render.resolution_percentage=100;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
camera=bpy.data.cameras.new('Rear review');camera.type='ORTHO';camera.clip_end=900
cam=bpy.data.objects.new('Rear review',camera);s.collection.objects.link(cam);s.camera=cam
def dockpoint(u,h,d):return native_to_pose@rear(u,h,d)
def photo(name,aim,eye,scale,w,height,showdock):
    for o in dockitems:o.hide_render=not showdock
    floor.hide_render=sweep.hide_render=not showdock
    cam.location=aim+Vector(eye).normalized()*(240 if height>700 else 125);cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    camera.ortho_scale=scale;s.render.resolution_x=w;s.render.resolution_y=height
    bpy.context.view_layer.update();loc=world_to_camera_view(s,cam,dockpoint(u,h,2.45))
    s.render.filepath=str(dest/(name+'.jpg'));bpy.ops.render.render(write_still=True)
    return [round(loc.x*w),round((1-loc.y)*height)]
markers={}
markers['overview']=photo('LAB-40-KOTL-docked-rear-r1',dockpoint(0,73,1),(.27,1.65,.21),204,850,1130,True)
for showdock,title in [(False,'free'),(True,'seated')]:
    markers[title]=photo('LAB-40-KOTL-corner-'+title+'-r1',dockpoint(-18.3,13.7,1),(.18,1.7,-.13),54,1150,645,showdock)
(dest/'motor-image-centers-r1.json').write_text(json.dumps(markers,indent=2)+'\n')
