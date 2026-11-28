"""Check the saved assembly against component geometry, flex, and the panel."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
scene=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
root=bpy.data.objects['LAB Pocket assembly']
supplied=sys.argv[sys.argv.index('--')+1:]
frame=bpy.data.objects[{'carrier':'Independent LCD carrier','trim':'Optional squiggle accessory'}[supplied[0]]]
bpy.data.collections['07 · Optional squiggle accessory'].hide_viewport=False
bpy.context.view_layer.update()
def triangles(obj):
    item=obj.evaluated_get(deps);mesh=item.to_mesh();mesh.calc_loop_triangles()
    coords=[item.matrix_world@v.co for v in mesh.vertices]
    tris=[tuple(t.vertices) for t in mesh.loop_triangles];item.to_mesh_clear();return coords,tris
fv,ft=triangles(frame);tree=BVHTree.FromPolygons(fv,ft,all_triangles=True)
bounds=[(min(v[i] for v in fv),max(v[i] for v in fv)) for i in range(3)]
clashes=[];tested=0
for o in root.children_recursive:
    if o.name in ('Independent LCD carrier','Optional squiggle accessory') or o.type not in ('MESH','CURVE') or o.name.startswith('LAB-Pocket-S31'):continue
    if supplied[0]=='carrier' and o.name.startswith(('Upper slide retaining tape','LCD active image')):continue
    corners=[o.matrix_world@Vector(v) for v in o.bound_box]
    if any(max(v[i] for v in corners)<a or min(v[i] for v in corners)>b for i,(a,b) in enumerate(bounds)):continue
    coords,poly=triangles(o)
    if not poly:continue
    tested+=1
    test=BVHTree.FromPolygons(coords,poly,all_triangles=True)
    crossing=tree.overlap(test)
    if crossing:
        clashes.append((o.name,len(crossing))); continue
    # A small component may be wholly enclosed without any triangle crossing.
    p=coords[0]
    def inside(direction):
        v=Vector(direction).normalized();start=p.copy();count=0
        for _ in range(100):
            hit,_,_,d=tree.ray_cast(start,v,200)
            if hit is None:break
            start=hit+v*.0005;count+=1
        return count%2
    if sum(inside(v) for v in ((.23,.15,1),(.31,1,.17),(1,-.13,.28)))>=2:
        clashes.append((o.name,'enclosed'))
output=Path(supplied[1])
output.write_text(json.dumps(dict(component_meshes_tested=tested,clashes=clashes),indent=2))
print('VERIFICATION',tested,clashes)
assert not clashes
