"""Blender --background -P render-r1.py -- <R4 KiCad export dir> <repository>."""
from pathlib import Path
import sys, json, math
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

work,repo = [Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
old=repo/'hardware/rev-4/main-40-m2-r3/source/camera-post-review-r1/render-r1.py'
# Reuse the board's published package fallback geometry. Omit the *entire*
# installed camera assembly on both PCB faces before setting out the loose parts.
body=old.read_text().split('parts=json.loads',1)[1].split('# Studio.')[0]
before, camera_and_rest=body.split('# The flex passes through',1)
_,after=camera_and_rest.split('# Missing STEP bodies for surrounding packages',1)
body=('parts=json.loads'+before+'# Missing STEP bodies for surrounding packages'+after)
body=body.replace('host-r3.glb','host-r4.glb').replace('LAB-40-M2-r3','LAB-40-solid-posts-r4')
exec(compile(body,str(old),'exec'))
bpy.context.view_layer.update()
device=[o for o in s.objects if o.type=='MESH']
T=Matrix.Translation
flip=Matrix.Rotation(math.pi,4,'Y')
source={o:o.matrix_world.copy() for o in device}
center_y=-31.3175
def min_z(M):
    return min((M@source[o]@Vector(p)).z for o in device for p in o.bound_box)
f_z=-min_z(Matrix.Identity(4))+.08
b_z=-min_z(flip)+.08
for o in device:
    rear=o.copy();s.collection.objects.link(rear)
    rear.name='Rear view • '+o.name
    rear.matrix_world=T((88,-center_y,b_z))@flip@source[o]
    o.matrix_world=T((-2,-center_y,f_z))@source[o]
def slab(name,center,dims,mt,r=.05):
    x,y,z=center;return block(name,x+101,78.8-y,z,*dims,mt,r)
def disk(name,center,r,h,mt):
    x,y,z=center;return cyl(name,x+101,78.8-y,z,r,h,mt)
def outline(name,points,bottom,thick,mt):
    n=len(points)
    vs=[(x,y,z) for z in (bottom,bottom+thick) for x,y in points]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update()
    obj=bpy.data.objects.new(name,me);s.collection.objects.link(obj);me.materials.append(mt)
    return obj
# 4-inch glass and flex envelope, dimensions from TL040HDS20-B1502A p15.
panelx=-94.;top=77.0; bottom=top-78.98;mid=(top+bottom)*.5
polar=mat('LCD polarizer',(.004,.010,.018),.24,.145)
glass=mat('Black glass border',(.009,.011,.013),.24,.19)
backshield=mat('LCD metal edge',(.30,.33,.35),.78,.31)
flexfoil=mat('FPC honey polyimide',(.54,.22,.057),.23,.38)
stiffener=mat('Amber PI stiffener',(.36,.18,.067),.24,.4)
carbon=mat('FPC insulating tape',(.04,.043,.041),.10,.51)
slab('5795 chassis',(panelx,mid,.705),(74.83,78.98,1.25),backshield,.16)
slab('5795 bezel',(panelx,mid,1.375),(74.66,78.78,.21),glass,.13)
slab('5795 active 71.93 square',(panelx,top-1.45-71.93/2,1.479),(71.93,71.93,.11),polar,.07)
def tab(x,y):return (panelx+x,bottom+y)
dsp=[(-17.0,.20),(-17,-11.6),(-16.4,-12.5),(-11.5,-12.5),(-10.25,-14.0),
     (-10.25,-25.40),(-9.98,-25.67),(9.98,-25.67),(10.25,-25.40),(10.25,-14.0),
     (11.5,-12.5),(16.1,-12.5),(16.8,-11.7),(16.8,.20)]
outline('Display flex 40p', [tab(x,y) for x,y in dsp],.12,.13,flexfoil)
slab('Display tail stiffener',(panelx,bottom-23.42,.306),(20.50,4.5,.12),stiffener,.06)
for x in (-12.4,11.1):
    slab('Display insulating patch',(panelx+x,bottom-7.9,.29),(7.1,8.4,.075),carbon,.16)
for i in range(40):
    slab('Display terminal contact',(panelx+(i-19.5)*.50,bottom-24.12,.109),(.29,3.0,.028),gold,.008)
# The Seeed 114993115 module is unplugged, lens up. The drawing's 70.5 mm
# overall length includes the 8.5 mm optical head and widened 12.5 mm terminal.
cy=-50.0;cx=panelx-29
def camp(x,y):return (cx+x,cy+y)
cam_tail=[(0,-3),(59.8,-3),(61.15,-3.52),(61.50,-6.25),(66.25,-6.25),
          (66.25,6.25),(61.50,6.25),(61.15,3.52),(59.8,3),(0,3)]
outline('Camera module flat FPC',[camp(x,y) for x,y in cam_tail],.115,.115,flexfoil)
slab('Camera terminal PI',(cx+64.60,cy,.285),(3.25,12.44,.11),stiffener,.06)
for i in range(24):
    slab('Camera terminal contact',(cx+64.9,cy+(i-11.5)*.5,.105),(2.67,.30,.03),gold,.008)
slab('Camera optical substrate',(cx,cy,.33),(8.5,8.5,.45),flexfoil,.13)
slab('OV5640 autofocus package',(cx,cy,1.65),(8.15,8.15,2.27),black,.26)
for name,z,radius,depth,mt in [('AF barrel',3.44,3.32,1.60,black),('Lens surround',4.37,3.04,.53,dark),('Lens coating',4.72,2.70,.24,lens),('Inner pupil',4.88,1.39,.10,black)]:
    disk(name,(cx,cy,z),radius,depth,mt)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=24,location=(cx,cy,4.94))
dome=bpy.context.object;dome.name='AR-coated optics';dome.scale=(2.20,2.20,.40)
coat=mat('Lens transmission',(.045,.081,.097),.18,.095)
bs=coat.node_tree.nodes.get('Principled BSDF');bs.inputs['Transmission Weight'].default_value=.72
setmat(dome,coat)
for poly in dome.data.polygons:poly.use_smooth=True
# Nearly normal projection preserves scale and keeps both faces readable.
floor=mat('Pale warm gray studio',(.55,.576,.566),0,.88)
bpy.ops.mesh.primitive_plane_add(size=2500,location=(0,0,.0));setmat(bpy.context.object,floor)
s.world=bpy.data.worlds.new('Teardown stage');s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.77,.83,.88,1);bg.inputs[1].default_value=.49
def lamp(name,pt,aim,watts,size,size_y,color):
    l=bpy.data.lights.new(name,'AREA');l.energy=watts;l.shape='RECTANGLE';l.size=size;l.size_y=size_y;l.color=color
    o=bpy.data.objects.new(name,l);s.collection.objects.link(o);o.location=pt
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
lamp('Broad key',(-100,26,210),(-15,0,0),340000,190,170,(1,.95,.91))
lamp('Side bounce',(155,-68,137),(45,-10,0),140000,115,135,(.88,.93,1))
lamp('Shell edge strip',(-164,98,67),(-88,16,0),50000,14,108,(.90,.95,1))
# A photographic black flag reflected by the powered-down glossy panel.
# The flag is invisible to the camera and does not cast a shadow on the PCB.
flag_mat=mat('Studio black flag',(.003,.004,.005),0,.85)
flag=slab('Reflected studio flag',(-72,40,26),(91,151,.08),flag_mat,.012)
flag.rotation_euler.z=math.radians(-26)
flag.visible_camera=False;flag.visible_shadow=False;flag.visible_diffuse=False
flag.visible_transmission=False
data=bpy.data.cameras.new('Two PCB faces');cam=bpy.data.objects.new('Two PCB faces',data);s.collection.objects.link(cam);s.camera=cam
data.type='ORTHO';data.ortho_scale=280;data.clip_end=1500
center=Vector((-2.2,-.7,1));direction=Vector((.023,-.153,1)).normalized()
right=Vector((0,1,0)).cross(direction).normalized();up=direction.cross(right).normalized()
cam.location=center+direction*340;cam.rotation_euler=Matrix((right,up,direction)).transposed().to_quaternion().to_euler()
s.render.engine='CYCLES';s.cycles.samples=36;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=14;s.render.image_settings.file_format='PNG'
s.render.resolution_x=2520;s.render.resolution_y=1610;s.render.resolution_percentage=100
s.render.filepath=str(work/'table.png')
bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
def px(x,y,z=1):
    q=world_to_camera_view(s,cam,Vector((x,y,z)));return [round(q.x*2520),round((1-q.y)*1610)]
marks={'display':px(panelx-37.415,top),'camera':px(cx-4.25,cy-4.25),
       'front':px(-42,82),'rear':px(48,82)}
(work/'anchors.json').write_text(json.dumps(marks))
