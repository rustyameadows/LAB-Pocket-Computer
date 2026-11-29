"""Compare installed shell interference against the unchanged V4 board, hardware and cables."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

pack,out=map(Path,sys.argv[sys.argv.index('--')+1:])
scene=bpy.context.scene
origin=bpy.data.objects['jauch lid'].location.copy()
def collider(o):
    evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh();mesh.calc_loop_triangles()
    verts=[evaluated.matrix_world@v.co for v in mesh.vertices]
    if not verts or not mesh.loop_triangles:
        evaluated.to_mesh_clear();return None
    tree=BVHTree.FromPolygons(verts,[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
    evaluated.to_mesh_clear()
    return tree,[(min(p[i] for p in verts),max(p[i] for p in verts)) for i in range(3)],verts[0]
def load_shell(path):
    bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.location=origin
    bpy.context.view_layer.update()
    result=collider(o);bpy.data.objects.remove(o,do_unlink=True);return result
def inside(tree,pt):
    votes=0
    for d in [(1,.134,.087),(.023,1,.29),(.081,.037,1)]:
        d=Vector(d).normalized();pos=pt.copy();hits=0
        for _ in range(60):
            point,_,_,_=tree.ray_cast(pos,d,230.)
            if point is None:break
            if (point-pos).length<.0005:return False
            hits+=1;pos=point+d*.0008
        votes+=hits%2
    return votes>=2
def contacts(shell,other):
    st,sb,_=shell;ot,ob,pt=other
    if any(lo>hi+.0001 or lo2>hi2+.0001 for (lo,hi2),(lo2,hi) in zip(sb,ob)):return False
    return bool(st.overlap(ot) or inside(st,pt))

objects={}
for o in list(scene.objects):
    if o.type not in ('MESH','CURVE') or o.hide_render or any(c.hide_render for c in o.users_collection):continue
    if o.name in ['jauch tray','jauch lid','Studio floor']:continue
    objects[o.name]=collider(o)
objects={k:v for k,v in objects.items() if v}
s=scene
# The screw head face and its shank translate together to the new seating planes.
for o in s.objects:
    if o.name.startswith(('Flush upper screw head','Mount shank')):
        o.location.z+=.05
    elif o.name.startswith(('Underside screw head','Closure shank')):
        o.location.z-=.31
bpy.context.view_layer.update()

for o in s.objects:
    if o.name in objects and o.name.startswith(('Flush upper screw head','Mount shank','Underside screw head','Closure shank')):
        objects[o.name]=collider(o)
for kind in ('hills','dunes'):
    study = pack/'studies/jauch-edge-r5'
    prior = [load_shell(study/f'LAB-40-Jauch-{kind}-{part}-r5.stl') for part in ('lid', 'tray')]
    previous = {name for name, other in objects.items() if any(contacts(sh, other) for sh in prior)}
    current = [load_shell(out/f'LAB-40-Jauch-{kind}-shell-r6.stl'),
               load_shell(out/'LAB-40-Jauch-common-bottom-plate-r6.stl')]
    revised = {name for name, other in objects.items() if any(contacts(sh, other) for sh in current)}
    report = {'visible_assembly_objects_checked':len(objects),'additional_contacting_objects_vs_r5': sorted(revised-previous)}
    print(kind,report,flush=True)
    assert not (revised-previous),report
    (out/f'LAB-40-Jauch-{kind}-board-check-r6.json').write_text(json.dumps(report,indent=2)+'\n')
