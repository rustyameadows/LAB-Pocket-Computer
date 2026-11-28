"""Render the approved R4 CAD in three states. Run in LAB-40-installed-v4.blend.
Arguments after -- are the output directory and proof, stills, or spin.
Spin can take inclusive first and exclusive final frame indices."""
import sys, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parent
args_in=sys.argv[sys.argv.index('--')+1:]
destination=Path(args_in[0]).resolve()
mode=args_in[1]
setup=root/'render-wave-r4.py'
# Reuse the exact installed tray, panel, steel tabs, magnets, and CAD transform.
exec(compile(setup.read_text().split("if run=='check':")[0],str(setup),'exec'))
destination.mkdir(exist_ok=True,parents=True)
frame=frames['sculpted']
frame.data.materials.clear()
frame.data.materials.append(mat('Coral satin review',(.79,.118,.076),.40))
floor=bpy.data.objects['Studio floor'];floor.hide_render=True
s.cycles.samples=32;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=15
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
s.render.resolution_percentage=100
# A camera-ray background keeps the blue sweep distinct from the light on the product.
world=s.world.node_tree
out=next(n for n in world.nodes if n.type=='OUTPUT_WORLD')
existing=out.inputs['Surface'].links[0].from_socket
blue=world.nodes.new('ShaderNodeBackground');blue.inputs['Color'].default_value=(.032,.078,.116,1)
mix=world.nodes.new('ShaderNodeMixShader')
rays=world.nodes.new('ShaderNodeLightPath')
world.links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
world.links.new(existing,mix.inputs[1]);world.links.new(blue.outputs[0],mix.inputs[2])
world.links.new(mix.outputs[0],out.inputs['Surface'])
s.render.film_transparent=False
def softbox(name,pos,aim,power,color,size):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.shape='DISK';l.size=size
    obj=bpy.data.objects.new(name,l);s.collection.objects.link(obj);obj.location=pos
    obj.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
softbox('Rear softbox',(-85,-65,-139),(0,10,0),265000,(.97,.98,1),98)
softbox('Rear edge light',(115,70,-95),(0,30,0),180000,(.80,.90,1),82)
parts=[frame,*magnet_objs]
product=[o for o in s.objects if o.type not in ('CAMERA','LIGHT','EMPTY')
         and o not in studio and not o.hide_render and not any(c.hide_render for c in o.users_collection)]
def state(which):
    for o in product:
        o.hide_render=((o not in parts) if which=='loose' else (o in parts and which=='bare'))
    assert all((not o.hide_render)==(which!='bare') for o in parts)
    assert all((not o.hide_render)==(which!='loose') for o in target_objs)
def exposure(label,aim,eye,span,size,up):
    eye=Vector(eye).normalized()
    right=Vector(up).cross(eye).normalized();vertical=eye.cross(right).normalized()
    cam.rotation_euler=Matrix((right,vertical,eye)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+eye*300
    cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.dof.use_dof=False
    s.render.resolution_x,s.render.resolution_y=size
    s.render.filepath=str(destination/(label+'.jpg'))
    bpy.ops.render.render(write_still=True)

def around(angle,elevation):
    a,e=map(math.radians,(angle,elevation))
    return (math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))

body=(0,.2,-1.0);rim=(0,off-2.15,5.85)
def shot(which,view):
    state(which);loose=which=='loose'
    if view=='hero':
        exposure(f'{which}-{view}',rim if loose else body,(.28,-.40,1.37),119 if loose else 183,
                 (940,840) if loose else (800,1100),(0,1,0))
    elif view in ('front','back'):
        exposure(f'{which}-{view}',rim if loose else body,(0,0,1 if view=='front' else -1),
                 112 if loose else 180,(900,865) if loose else (760,1110),(0,1,0))
    elif view=='under-detail':
        exposure(f'{which}-{view}',rim if loose else body,(.44,-.69,-1.13),120 if loose else 185,
                 (920,775) if loose else (800,1080),(0,1,0))
    elif view=='corner':
        exposure(f'{which}-{view}',(28.5,off-34,4.4),around(38,20),69,(1040,710),(0,0,1))
    else:
        n=int(view.split('-')[-1])
        # Same aim, focal scale, elevation and layout as the marked keypad reference.
        exposure(f'{which}-{view}',(0,off-1.6,5.2),around(n*45,16),137,(910,497),(0,0,1))

if mode=='proof':
    s.cycles.samples=12
    for which in ('mounted','bare','loose'):
        for view in ('hero','side-0','under-detail'):shot(which,view)
elif mode=='stills':
    s.cycles.samples=80
    for which in ('mounted','bare','loose'):
        for view in ('hero','front','back','under-detail','corner',*[f'side-{n}' for n in range(8)]):
            shot(which,view)
elif mode=='spin':
    # Orthographic long-axis orbit: front, right edge, rear, left edge.
    # Slight keypad-end pitch makes the frame depth visible throughout the rotation.
    s.cycles.samples=24
    for i in range(int(args_in[2]) if len(args_in)>2 else 0,int(args_in[3]) if len(args_in)>3 else 48):
        a=2*math.pi*i/48
        eye=(math.sin(a),-.195,math.cos(a))
        for which in ('mounted','bare','loose'):
            state(which)
            exposure(f'{which}-{i:03}',rim if which=='loose' else body,eye,
                    128 if which=='loose' else 180,(480,670),(0,1,0))
else:raise ValueError(mode)
