"""Fit and photograph a removable study mesh in the unmodified, populated V4 assembly."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:];meshpath,output=map(Path,args[:2]); output.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene; studio=set(bpy.data.collections['05 · Photo studio'].objects)
old=bpy.data.collections['06 · Independent LCD carrier and retaining tape']
old.hide_render=True
flip=Matrix.Rotation(math.pi,4,'Y')
for o in [o for o in s.objects if not o.parent and o not in studio]:
 o.matrix_world=flip@o.matrix_world
bpy.ops.wm.stl_import(filepath=str(meshpath.resolve()));tray=bpy.context.object;tray.name='Proposed recessed tray'
# Start from native KiCad (y down) coordinates. Normals are recalculated after mirroring.
import bmesh
bm=bmesh.new();bm.from_mesh(tray.data)
for v in bm.verts:v.co=Vector((v.co.x-101,s['board_mid_y_mm']-v.co.y,v.co.z))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(tray.data);bm.free()
tray.data.materials.append(bpy.data.materials['Matte graphite carrier'])
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
def geometry(o):
 ob=o.evaluated_get(deps);mesh=ob.to_mesh()
 if not mesh:return None,[]
 mesh.calc_loop_triangles(); vs=[ob.matrix_world@v.co for v in mesh.vertices]
 poly=[list(t.vertices) for t in mesh.loop_triangles];ob.to_mesh_clear()
 if not poly:return None,[]
 return BVHTree.FromPolygons(vs,poly,all_triangles=True),vs
tree,_=geometry(tray);clashes=[]
for o in s.objects:
 if o==tray or o.hide_render or any(c.hide_render for c in o.users_collection) or o.type not in ('MESH','CURVE') or o in studio:continue
 vs=[o.matrix_world@Vector(v) for v in o.bound_box]
 if max(v.z for v in vs)<1.749 or min(v.z for v in vs)>4.601 or min(v.y for v in vs)>79 or max(v.y for v in vs)<0:continue
 ot,vs=geometry(o)
 if ot is None:continue
 intersect=tree.overlap(ot)
 if intersect:clashes.append([o.name,len(intersect)])
 else:
  pt=vs[0];hit,normal,*_=tree.find_nearest(pt)
  if hit is not None and (pt-hit).dot(normal)<-.002:clashes.append([o.name,'contained'])
print('CLASHES:',clashes,flush=True)
if len(args)>2 and args[2]=='qa':sys.exit(0)
assert not clashes
# The two nominal 0.15 mm bond lines are included in the rendered stack.
psa=bpy.data.materials.new('Study bond film');psa.diffuse_color=(.085,.075,.058,1)
def strip(x,y,bottom,w,h):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x-101,s['board_mid_y_mm']-y,bottom+.075))
 obj=bpy.context.object;obj.name='Proposed die-cut bond strip';obj.dimensions=(w,h,.15);obj.data.materials.append(psa)
for x,y,w,h in [(68,34,7,3.5),(134,36,7,3.5),(68,99,6,3),(136,88,3,4),(68,106,3,4)]:
 strip(x,y,1.60,w-.35,h-.35)
for x in (66.1,135.9):
 for y in (48,91):strip(x,y,4.6,2,12)
cam=s.camera
bpy.data.objects['Studio floor'].location.z=-13.42
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=10
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95;s.render.resolution_percentage=100
lcd=bpy.data.collections['03 · Removable display and its flex']
for name,aim,eye,span,dims in [('front',(0,0,3),(0,0,1),177,(730,1150)),
                               ('edge',(34,8,3),(1,-.65,.47),60,(1020,660)),
                               ('tray',(0,40,2),(.16,-.28,1.6),106,(990,870))]:
 lcd.hide_render=name=='tray'
 back=Vector(eye).normalized();right=Vector((0,1,0)).cross(back).normalized();up=back.cross(right).normalized()
 cam.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
 cam.location=Vector(aim)+back*245;cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.dof.use_dof=False
 s.render.resolution_x,s.render.resolution_y=dims
 s.render.filepath=str(output/f'LAB-40-hidden-mount-{name}-study-r1.jpg')
 bpy.ops.render.render(write_still=True)
