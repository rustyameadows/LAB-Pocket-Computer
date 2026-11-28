"""Render on the populated R8 donor scene. Run blender -b donor.blend -P render-v4.py."""
import bpy, math, sys, json, os, subprocess, tempfile
from pathlib import Path
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parents[1]
kind=os.environ.get('LAB_PACK','jauch')
top={'jauch':13.30,'adafruit':13.30,'slim':11.30}[kind]
s=bpy.context.scene
size=s['panel_code']; origin=Vector((0,s['board_mid_y_mm']-123.0,0))
cam=s.camera
studio=bpy.data.collections['05 · Photo studio']
cells=list(bpy.data.collections['04 · Bonded pack and leads'].objects)
for o in cells:o.hide_render=True
for o in bpy.data.objects:
    if o.name.startswith(('J6 ·','J6_')):o.hide_render=True
# Replace the donor's combined R5 copper, mask and silk with V4 KiCad geometry.
# This removes the former J6 outline and holes from the simulated production board.
for ob in list(bpy.data.collections['01 · PCB and populated lands'].objects):
    if ob.name.startswith('LAB-Pocket-S31') and ob.type=='MESH': ob.hide_render=True
oldobjects=set(bpy.data.objects)
board=root/'electrical'/str(size)/f'LAB-Pocket-S31-{size}-battery-v4.kicad_pcb'
glb=Path(tempfile.gettempdir())/f'lab-host-{size}-art-v4.glb'
if not glb.exists() or glb.stat().st_mtime<board.stat().st_mtime:
    subprocess.run(['kicad-cli','pcb','export','glb','--no-components','--include-pads',
        '--include-soldermask','--include-silkscreen','--include-tracks','--force','-o',str(glb),str(board)],check=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
added=set(bpy.data.objects)-oldobjects
saved={o:o.matrix_world.copy() for o in added if o.type=='MESH'}
body=next(o for o in saved if o.data.name.endswith('_PCB'))
width=max((saved[body]@Vector(v)).x for v in body.bound_box)-min((saved[body]@Vector(v)).x for v in body.bound_box)
factor=1000 if width<1 else 1
trans=Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation((-101,s['board_mid_y_mm'],0))@Matrix.Scale(factor,4)
for o,wm in saved.items():
    n=o.data.name
    mt='Charcoal solder resist' if 'soldermask' in n else 'Ivory silkscreen' if 'silkscreen' in n else 'Cut glass-fiber board' if '_PCB' in n else 'Immersion gold' if '_pad' in n else 'Rolled flex copper'
    o.parent=None;o.matrix_world=trans@wm
    o.data.materials.clear();o.data.materials.append(bpy.data.materials[mt])
for o in added:
    if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
# Apply the actual footprint translations and switch rotation to the existing fitted components.
import re
placement=json.loads((root/'source/placement-v4.json').read_text())['placements']
donor_board=root.parent/'battery-cartridge-r2/electrical/40/LAB-Pocket-S31-40-battery-v2.kicad_pcb'
query="import json,pcbnew,sys;b=pcbnew.LoadBoard(sys.argv[1]);print(json.dumps({f.GetReference():[f.GetPosition().x/1e6,f.GetPosition().y/1e6] for f in b.GetFootprints()}))"
oldpos=json.loads(subprocess.check_output(['/usr/bin/python3','-c',query,str(donor_board)],text=True))
def board_pos(x,y):return Vector((101-x,s['board_mid_y_mm']-y,0))
changed=set()
for o in list(bpy.data.objects):
    m=re.match(r'^([A-Z]+[0-9]+)(?: | ·| •)',o.name)
    ref=m.group(1) if m else ('J5' if o.name.startswith(('Audio jack body','TRRS ')) else None)
    if ref in placement and ref in oldpos:
        nx,ny,*degrees=placement[ref];oldp=board_pos(*oldpos[ref]);p=board_pos(nx,ny)
        rot=Matrix.Rotation(math.radians(-degrees[0] if degrees else 0),4,'Z')
        o.matrix_world=Matrix.Translation(p)@rot@Matrix.Translation(-oldp)@o.matrix_world;changed.add(ref)
assert {'LS1','LS2','J5','SW21','MK1','MK2','U31','Y1','C158'}<=changed
moves=json.loads((root/'source/board-moves-v4.json').read_text())
assert set(moves)<=changed, set(moves)-changed
original=set(bpy.data.objects)
objects={}; group='host'
def keep(o,n,m=None):
    o.name=n
    if m: o.data.materials.append(m)
    objects[o]=group
    return o
def material(n,rgb,metal=0,rough=.4):
    m=bpy.data.materials.new(n);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m
case=material('V4 basalt satin',(.103,.156,.150),.08,.38);lidmat=material('V4 mist green',(.30,.41,.37),.08,.36)
gold=material('Selectively plated hard gold',(.94,.55,.12),.82,.24);steel=material('Bright zinc steel',(.48,.50,.48),.8,.25)
black=material('Black insulated lead',(.018,.022,.023),0,.44);red=material('Protected red lead',(.55,.018,.013),0,.37)
cream=material('Thermistor film',(.82,.41,.10),.15,.33);mask=material('Terminal board FR4',(.03,.17,.13),.15,.36)
dark=material('Drive recess',(.030,.035,.04),.45,.4); ivory=material('Package marking',(.72,.77,.68),.05,.5)
def stl(k,p,m):
    bpy.ops.wm.stl_import(filepath=str(root/'mechanical'/f'{k}-{p}-v4.stl'))
    o=keep(bpy.context.object,k+' '+p,m);o.location=origin
    mod=o.modifiers.new('Molded edge highlights','BEVEL');mod.width=.13;mod.segments=3;mod.limit_method='ANGLE'
    mod=o.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return o
def box(n,p,d,m,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=origin+Vector(p));o=keep(bpy.context.object,n,m);o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Radius','BEVEL');mod.width=bevel;mod.segments=3
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def cylinder(n,p,r,h,m,verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=h,location=origin+Vector(p));return keep(bpy.context.object,n,m)
def text(n,p,h,m):
    c=bpy.data.curves.new(n,'FONT');c.body=n;c.size=h;c.align_x='CENTER';c.align_y='CENTER';o=bpy.data.objects.new(n,c);s.collection.objects.link(o);o.location=origin+Vector(p);return keep(o,n,m)
def bore(o,tool):
    mod=o.modifiers.new('Recess','BOOLEAN');mod.object=tool;mod.operation='DIFFERENCE'
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
    del objects[tool];bpy.data.objects.remove(tool,do_unlink=True)
def flat_screw(x,y,face,d,length,upward=False):
    # CSK nominal length includes head. Surface is the broad driver face.
    sign=1 if upward else -1
    radius=1.90 if d==2 else 1.50
    cone_h=radius-d/2
    shaft=cylinder('Closure shank' if upward else 'Mount shank',
        (x,y,face+sign*(length+cone_h)/2),d/2,length-cone_h,steel)
    col=steel if upward else graphite
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=(radius if upward else d/2),
        radius2=(d/2 if upward else radius),depth=cone_h,location=origin+Vector((x,y,face+sign*cone_h/2)))
    head=keep(bpy.context.object,'Underside screw head' if upward else 'Flush upper screw head',col)
    for rot in (0,math.pi/2):
        bit=box('recess tool',(x,y,face),(.22*d,1.12*d,.74*d),None);bit.rotation_euler.z=rot;bore(head,bit)
def wire(n,pts,r,m):
    c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.resolution_u=16;c.bevel_depth=r;c.bevel_resolution=4
    sp=c.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for bp,p in zip(sp.bezier_points,pts):bp.co=origin+Vector(p);bp.handle_left_type=bp.handle_right_type='AUTO'
    if n=='Factory insulated PH lead':
        v=[origin+Vector(p) for p in pts]
        for i,bp in enumerate(sp.bezier_points):
            prev=v[max(0,i-1)];nxt=v[min(len(v)-1,i+1)]
            tangent=(nxt-prev).normalized();h=min((v[i]-prev).length,(nxt-v[i]).length,3.0)*.31
            bp.handle_left_type=bp.handle_right_type='FREE';bp.handle_left=v[i]-h*tangent;bp.handle_right=v[i]+h*tangent
    o=bpy.data.objects.new(n,c);s.collection.objects.link(o);return keep(o,n,m)
def finger(x,free):
    h=1.7 if free else 1.50
    # Rolled top tip and sloped titanium copper beam per S7121-42R drawing.
    points=[(1.34,.055),(-.94,.055),(-1.15,.105),(-1.29,.24),(-1.31,.42),(-1.22,.57),(-.15,h-.15),(.02,h-.05),(.92,h-.05),(1.10,h-.10),(1.19,h-.23),(1.17,h-.39),(1.06,h-.49),(.70,h-.49)]
    verts=[tuple(origin+Vector((x+side,-39.7+y,z))) for y,z in points for side in (-.73,.73)]
    faces=[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)]
    mesh=bpy.data.meshes.new('Contact formed strip');mesh.from_pydata(verts,[],faces)
    o=bpy.data.objects.new('Leaf',mesh);s.collection.objects.link(o);keep(o,'Harwin '+('free' if free else 'loaded'),gold)
    mod=o.modifiers.new('0.10 mm strip','SOLIDIFY');mod.thickness=.10;mod.offset=0
    mod=o.modifiers.new('Stamped edges','BEVEL');mod.width=.037;mod.segments=3
    return o
graphite=material('Graphite screw finish',(.105,.115,.115),.72,.30)
mounts=[(0,44.2),(0,-45.4)]
closes=[(-21,44.4),(22,-44.4)]
for x,y in mounts:
    post=cylinder('Blind threaded boss',(x,y,1.25),1.65,2.5,steel)
    bore(post,cylinder('Blind thread void',(x,y,2.0),.68,2,None))
    cylinder('SMT mount land',(x,y,.015),2,.03,steel)
for x in (-4.8,-1.6,1.6,4.8):
    box('Spring solder land',(x,-39.7,.015),(1.90,3.10,.03),steel,.03)
    group='free';finger(x,True);group='loaded';finger(x,False);group='host'
group='tray';stl(kind,'tray',case)
group='lid';stl(kind,'lid',lidmat)
group='mount-screws'
for x,y in mounts:flat_screw(x,y,top-.05,1.6,10 if kind=='slim' else 12)
group='close-screws'
for x,y in closes:flat_screw(x,y,.36,2,8,True)
group='nuts'
for x,y in closes:
    o=cylinder('Captive M2 nut',(x,y,6.665),2.31,1.60,steel,6);bore(o,cylinder('Nut bore',(x,y,6.665),.86,2,None))
group='terminal'
end=-36.5 if kind=='jauch' else -28.7
box('Terminal PCB',(0,(end-42)/2,1.910),(23,end+42,.780),mask,.08)
for i,x in enumerate((-4.8,-1.6,1.6,4.8)):
    box(['V+','TS','GND','RATE'][i]+' gold underside contact',(x,-39.7,1.511),(2.25,3.25,.022),gold,.07)
for x,n in ([(-8,'+'),(-2,'T'),(2,'T−'),(8,'−')] if kind=='jauch' else []):
    box('Upper termination '+n,(x,-39.65,2.31),(2.2,2.6,.04),steel,.09)
# Jauch CAD's foil perimeter is centered 3.25 mm farther up the board in R8.
group='inside'
if kind=='jauch':
    pouch=[o for o in cells if o.name.startswith('BT1 ·')]
    for o in pouch:
        o.hide_render=False
        o.matrix_world=Matrix.Translation((0,10.25,2.55))@o.matrix_world
        objects[o]=group
    for x,dx,r,m in [(-6.4,-8,.58,red),(6.4,8,.58,black)]:
        wire('Insulated factory output',[(x,-33.7,7.2),(x*2.20,-34.6,7.6),(x*2.30,-36.2,6.5),(dx,-36.5,6.5),(dx,-38.95,4.25),(dx,-39.65,2.72)],r,m)
    # Film sensor on the pouch face; tails fold into the two internal sensor lands.
    film=box('Semitec JT sensor',(-2.2,-23,10.69),(3.6,12,.28),cream,.12)
    for x,ex in [(-2.9,-2),(-1.3,2)]:
        wire('Insulated sensor tail',[(x,-28.5,10.57),(x,-31,10.5),(x,-35.9,8),(ex,-38,5.8),(ex,-39.65,2.46)],.17,cream)
else:
    w,l,t=(50.5,62.5,8.1) if kind=='adafruit' else (35.3,62.3,5.3)
    silver=material('Heat sealed foil',(.58,.64,.62),.72,.29)
    white=material('PH ivory nylon',(.78,.79,.71),.03,.38)
    z0=2.87; sy=8; y0=sy-l/2
    box('Protected pouch folded perimeter',(0,sy,z0+t*.42),(w,l,t*.80),silver,.75)
    box('Formed foil pouch',(0,sy+1.3,z0+t/2),(w-.9,l-3.6,t),silver,1.2)
    box('Protected short edge',(0,y0+2.1,z0+t*.38),(w-.9,4.1,t*.72),cream,.5)
    desc='Adafruit #328    2500 mAh' if kind=='adafruit' else 'Adafruit #258    1200 mAh'
    box('Cell identification label',(0,sy+3,z0+t+.03),(w*.76,24,.06),white,.03)
    text(desc,(0,sy+3,z0+t+.075),1.9,dark)
    # Simplified JST housing envelope, open mating mouth towards the pouch.
    base=box('JST side entry base',(0,-34.0,2.62),(7.9,7.4,.62),white,.1)
    for sign in (-1,1):
        box('JST socket side wall',(sign*3.04,-33.7,4.0),(.7,6.8,3.4),white,.12)
        box('JST SMT anchor',(sign*3.35,-31.1,2.4),(1.5,3.4,.18),steel,.05)
    box('JST socket roof',(0,-34.0,5.55),(6.7,6.6,.65),white,.13)
    box('Factory PH plug',(0,-30.55,4.12),(4.5,5.2,2.5),white,.20)
    # Open lead bay and side channels store untensioned service loops.
    for side,mat in [(1,red),(-1,black)]:
        ex=side*(w/2-3.0); lane=side*(w/2+2.6)
        points=[(side*3.2,y0+1,z0+t*.40),(ex,y0-2,6.60),(lane,y0+1.8,6.1),
                (lane,y0+18.5+(10.4 if kind=="slim" else 3.0),6.1),(side*(w/2+4.25),y0+19.3+(10.4 if kind=="slim" else 3.0),6.1),
                (side*(w/2+4.25),y0-2.4,6.4),(side*(w/2-2),-27.2,6.0),
                (side*7,-26.9,5.7),(side*1,-28.05,4.15)]
        wire('Factory insulated PH lead',points,.47,mat)
    for x in (-8,8): box('Internal temperature landing',(x,-33,2.31),(2,2.6,.04),steel,.08)
    box('JT film sensor',(0,y0+6,2.7+t+.15),(3.6,11,.28),cream,.10)
    for x,dx in [(-.8,-8),(.8,8)]:
        wire('Sensor tail',[(x,y0+.9,2.7+t),(x,y0-2,6.3),(dx,-28,6.1),(dx,-33,2.49)],.16,cream)
group='section'
box('Local board section',(0,-39.7,-.8),(21,5.2,1.6),case,.04)
group='mark'
text('LAB  /  POCKET',(0,7,top+.015),3.15,ivory)
text({'jauch':'4820','adafruit':'2500','slim':'1200'}[kind]+' mAh    /    1S', (0,1.5,top+.014),1.62,ivory)
# Capture starting transforms and hide groups per shot.
bpy.context.view_layer.update()
basis={o:o.matrix_world.copy() for o in objects}
cam.data.type='ORTHO';cam.data.clip_end=1300;cam.data.dof.use_dof=False
s.render.engine='CYCLES';s.cycles.samples=56;s.cycles.adaptive_threshold=.032;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=10;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
s.render.resolution_percentage=100
closed={'tray','lid','mark','mount-screws','close-screws','nuts','terminal','inside','host','loaded'}
openpack=closed-{'lid','mark','close-screws'}
rear=set(original)-set(cells)-set(studio.objects)-{cam}
prior={o:o.hide_render for o in rear}
cases=[
 ('mounted',closed,(0,-3,3),(.29,-.35,1.58),178,(720,1050)),
 ('rear',closed,(0,0,2),(0,0,1),180,(766,1120)),
 ('open',closed-{'lid','mark','mount-screws','nuts','close-screws'},(0,origin.y,5),(.23,-.35,1.55),120,(770,880)),
 ('whole-pcb',{'host','free'},(0,0,2),(0,0,1),180,(766,1120)),
 ('exploded',(closed-{'loaded'})|{'free'},(0,origin.y+4,109),(1,-.65,.47),305,(1500,1570)),
 ('pack-lands',{'tray','terminal','lid','close-screws','nuts'},(0,origin.y-39.7,top+1),(.12,-.60,1.2),29,(1040,620)),
 ('board-springs',{'host','free'},(0,origin.y-39.7,1),(.12,-.60,1.2),29,(1040,620)),
 ('controls',closed,(0,s['board_mid_y_mm']-52,2),(.06,-.35,1.35),87,(1120,660)),
 ('underside',{'tray','terminal','lid','close-screws','nuts'},(0,origin.y,10),(.20,-.30,1.48),117,(760,960)),
 ('side-elevation',closed-{'host','loaded'},(0,origin.y,7.0),(1,0,0),110,(1320,292)),
 ('profile',closed,(0,origin.y+3,5),(1,-.24,.26),119,(1150,585)),
]
pts={'mount-top':(0,44.2,top-.05),'mount-bottom':(0,-45.4,top-.05),'closure-upper':(-21,44.4,.36),'closure-lower':(22,-44.4,.36),'contacts':(0,-39.7,1.5)}
from bpy_extras.object_utils import world_to_camera_view
coords={}
for label,groups,aim,eye,scale,dims in cases:
    if kind!='jauch' and label not in ('mounted','open','exploded','side-elevation'):continue
    if os.environ.get('LAB_SHOT') and label!=os.environ['LAB_SHOT']:continue
    for o in rear:o.hide_render=prior[o] or label in ('underside','pack-lands','side-elevation')
    for o in objects:
        o.hide_render=objects[o] not in groups;o.matrix_world=basis[o]
        if label in ('underside','pack-lands') and objects[o] in groups:
            transform=Matrix.Translation(origin+Vector((0,0,top+1)))@Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation(-origin)
            o.matrix_world=transform@basis[o]
        if label=='exploded':
            # Separation only along the installation axis. Cell and terminal board
            # lift together with their wires attached. The clamp and closure
            # fasteners enter opposite faces and are shown on their proper sides.
            dz={'close-screws':34,'tray':58,'terminal':110,'inside':110,
                'nuts':157,'lid':178,'mark':178,'mount-screws':216}.get(objects[o],0)
            o.matrix_world=Matrix.Translation((0,0,dz))@basis[o]
    back=Vector(eye).normalized()
    ref=Vector((0,0,1)) if label in ('profile','exploded','side-elevation') else Vector((0,1,0))
    right=ref.cross(back).normalized();up=back.cross(right).normalized()
    cam.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+back*275;cam.data.ortho_scale=scale
    s.render.resolution_x,s.render.resolution_y=dims
    path=root/'review'/f'LAB-40-{kind}-{label}-v4.jpg'
    s.render.filepath=str(path);bpy.context.view_layer.update()
    if label=='mounted':
        import runpy
        runpy.run_path(str(root/'source/check-assembly-v4.py'))['inspect'](root,size,kind)
        if os.environ.get('LAB_QA_ONLY'):break
        if kind=='jauch':
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(root/'mechanical'/'LAB-40-installed-v4.blend'),compress=True)
    coords[label]={}
    for key,pt in pts.items():
        pos=origin+Vector(pt)
        if label in ('underside','pack-lands'):pos=transform@pos
        q=world_to_camera_view(s,cam,pos);coords[label][key]=[round(q.x*dims[0]),round((1-q.y)*dims[1])]
    if label=='exploded':
        # Lift two softboxes with the assembly to illuminate the separated layers.
        lights=[]
        for name,loc,power,ar in [('Upper key',(55,50,290),440000,155),('Upper fill',(-95,-80,205),220000,120)]:
            light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='DISK';light.size=ar
            obj=bpy.data.objects.new(name,light);s.collection.objects.link(obj);obj.location=loc
            obj.rotation_euler=(Vector((0,origin.y,145))-obj.location).to_track_quat('-Z','Y').to_euler()
            lights.append(obj)
        bpy.context.view_layer.update()
        for key,pt in {'mounting':(0,-45.4,top+215.95),'lid':(28,0,top+177),
                       'nut':(22,-44.4,163.665),'cell':(20,-18,120),
                       'terminal':(8,-39.7,112.3),'tray':(28,0,64),
                       'closure':(22,-44.4,38),'standoff':(0,-45.4,2.5),
                       'springs':(1.6,-39.7,1.7)}.items():
            q=world_to_camera_view(s,cam,origin+Vector(pt))
            coords[label][key]=[round(q.x*dims[0]),round((1-q.y)*dims[1])]
        if kind=='jauch':
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(root/'mechanical'/'LAB-40-exploded-v4.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
    if label=='exploded':
        for obj in lights:bpy.data.objects.remove(obj,do_unlink=True)
if coords:
    suffix='-'+os.environ['LAB_SHOT'] if os.environ.get('LAB_SHOT') else ''
    (root/'validation'/f'landmarks-{kind}{suffix}-v4.json').write_text(json.dumps(coords,indent=1))

