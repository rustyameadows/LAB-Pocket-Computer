"""Render four-inch V4 host with the three-post trial. Blender args: model dir, out, pack."""
from pathlib import Path
import sys, math,json
import bpy, bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
models,out,pack=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
studio=set(bpy.data.collections['05 · Photo studio'].objects)
lcd=bpy.data.collections['03 · Removable display and its flex']
for col in bpy.data.collections:
    if col.name.startswith('06 ·') or 'optional' in col.name.lower():col.hide_render=True
flip=Matrix.Rotation(math.pi,4,'Y')
for o in [o for o in s.objects if not o.parent and o not in studio]:
    o.matrix_world=flip@o.matrix_world
def material(name,color,rough,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
    return m
def imported(name,file,mat):
    bpy.ops.wm.stl_import(filepath=str(models/(file+'.stl')))
    ob=bpy.context.object;ob.name=name
    bm=bmesh.new();bm.from_mesh(ob.data)
    for v in bm.verts:v.co=Vector((v.co.x-101,s['board_mid_y_mm']-v.co.y,v.co.z))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(ob.data);bm.free()
    ob.data.materials.append(mat)
    return ob
def cuboid(name,x,y,z,w,h,depth,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x-101,s['board_mid_y_mm']-y,z+depth/2))
    ob=bpy.context.object;ob.name=name;ob.dimensions=(w,h,depth);ob.data.materials.append(mat)
    return ob
steel=material('Tin plated steel',(.54,.58,.60),.29,.73)
screwmat=material('Zinc screw',(.54,.60,.67),.28,.81)
polymer=material('Satin graphite polymer',(.12,.15,.17),.4)
gold=material('Metal land',(.52,.31,.105),.28,.74)
tape=material('Panel film',(.16,.14,.12),.52)
tray=imported('Recessed screen tray','LAB-40-carrier-native-r1',polymer)
post=imported('Soldered threaded posts','LAB-40-steel-posts-native-r1',steel)
screws=imported('Three flush M1.6 screws','LAB-40-flush-screws-native-r1',screwmat)
land=imported('Mounting lands','LAB-40-solder-lands-native-r1',gold)
film=[cuboid('Panel bond strip',x,y,4.60,2,12,.15,tape) for x in (66.1,135.9) for y in (48,91)]
for item in json.loads((pack/'source/swap-frames-r1/checks/nominal-fit-r1.json').read_text())['locations']:
    x,y=item['strike_kicad']
    cuboid('Frame strike and bond',x,y,1.60,2,6,.17,tape)
    cuboid('Frame strike',x,y,1.77,2,6,.50,steel)
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
def geom(ob):
    e=ob.evaluated_get(deps);mesh=e.to_mesh();mesh.calc_loop_triangles()
    coords=[e.matrix_world@v.co for v in mesh.vertices]
    faces=[tuple(t.vertices) for t in mesh.loop_triangles];e.to_mesh_clear()
    if not faces:return None,[]
    return BVHTree.FromPolygons(coords,faces,all_triangles=True),coords
def bounds(vertices):
    return [(min(v[i] for v in vertices),max(v[i] for v in vertices)) for i in range(3)]
def near(a,b):
    return all(x[1]>=y[0] and y[1]>=x[0] for x,y in zip(a,b))
ref,rv=geom(tray);limits=bounds(rv)
overlap=[];tested=[]
for o in s.objects:
    if o in [tray,post,land,screws,*film] or o in studio or o.type not in ('MESH','CURVE') or o.hide_render or any(c.hide_render for c in o.users_collection):continue
    if not near(limits,bounds([o.matrix_world@Vector(v) for v in o.bound_box])):continue
    tree,vs=geom(o)
    if not tree:continue
    tested.append(o.name);n=len(ref.overlap(tree))
    if n:overlap.append([o.name,n])
    else:
        pt=vs[0];hit,nrm,*_=ref.find_nearest(pt)
        if hit is not None and (pt-hit).dot(nrm)<-.006:overlap.append([o.name,'contained'])
(out/'model-check-r1.json').write_text(json.dumps({'objects_in_carrier_bounds':tested,'carrier_clashes':overlap},indent=2)+'\n')
print('CARRIER INTERSECTIONS',overlap,flush=True)
if overlap:raise RuntimeError(overlap)
floor=bpy.data.objects['Studio floor'];floor.location.z=-13.42
floor.data.materials.clear();floor.data.materials.append(material('Blue-grey work surface',(.17,.22,.245),.8))
s.render.engine='CYCLES';s.cycles.samples=90;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=14
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94;s.render.resolution_percentage=100
cam=s.camera
def shot(name,aim,eye,span,w,h):
    back=Vector(eye).normalized();right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right)
    cam.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+back*265;cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.dof.use_dof=False
    s.render.resolution_x,s.render.resolution_y=w,h
    s.render.filepath=str(out/f'LAB-40-{name}-r1.jpg')
    bpy.ops.render.render(write_still=True)
def tray_visible(on):
    for ob in [tray,screws,*film]:ob.hide_render=not on
lcd.hide_render=True;tray_visible(False)
shot('board-posts',(0,34,1),(.21,-.39,1.55),106,760,800)
tray_visible(True)
shot('tray-secured',(0,34,1),(.21,-.39,1.55),106,760,800)
lcd.hide_render=False
shot('display-installed',(0,34,1),(.21,-.39,1.55),106,760,800)
# Lift the carrier and screws in Z, with the display unplugged and lifted clear.
lcd.hide_render=True
tray.location.z+=7.5;screws.location.z+=11.7
for ob in film:ob.location.z+=7.5
shot('mount-detail',(31.8,s['board_mid_y_mm']-36.5,7.5),(.52,-.91,.54),26,950,700)
# Invert the carrier around its upper-right post to expose the locating recess.
for ob in s.objects:
    if ob not in studio and ob!=tray:ob.hide_render=True
pivot=Vector((33,s['board_mid_y_mm']-36.5,3.6))
tray.matrix_world=Matrix.Translation(pivot)@Matrix.Rotation(math.pi,4,'X')@Matrix.Translation(-pivot)
shot('underside-pocket',pivot,(.52,.70,1.02),22,950,700)
