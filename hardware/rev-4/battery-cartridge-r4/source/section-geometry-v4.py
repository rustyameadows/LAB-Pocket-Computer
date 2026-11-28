"""Cut the installed Blender solids through the second spring and upper mounting screw."""
import bpy,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
origin=Vector((0,scene['board_mid_y_mm']-123,0))
deps=bpy.context.evaluated_depsgraph_get()
sections={'spring':(-1.563,-39.7),'mount':(.035,44.2)}
cuts={key:{} for key in sections}
def part(obj):
    for prefix,name in [('jauch tray','tray'),('jauch lid','lid'),('Harwin loaded','spring'),('Terminal PCB','terminal'),
                        ('Blind threaded boss','post'),('Mount shank','screw'),('Flush upper screw head','screw'),
                        ('Spring solder land','land'),('SMT mount land','land')]:
        if obj.name.startswith(prefix):return name
    if 'gold underside contact' in obj.name:return 'gold'
    if obj.data.name.endswith('-v4_PCB'):return 'board'
    if '-v4_soldermask' in obj.data.name:return 'mask'
for o in scene.objects:
    if o.type!='MESH' or o.hide_render:continue
    name=part(o)
    if not name:continue
    ob=o.evaluated_get(deps)
    mesh=ob.to_mesh()
    mesh.calc_loop_triangles()
    vertices=[ob.matrix_world@v.co-origin for v in mesh.vertices]
    for key,(plane,center) in sections.items():
        if min(v.x for v in vertices)>=plane or max(v.x for v in vertices)<=plane:continue
        edges=[]
        for tri in mesh.loop_triangles:
            points=[vertices[i] for i in tri.vertices];hits=[]
            for a,b in zip(points,points[1:]+points[:1]):
                if (a.x<plane)!=(b.x<plane):
                    p=a.lerp(b,(plane-a.x)/(b.x-a.x))
                    hits.append([round(p.y-center,5),round(p.z,5)])
            if len(hits)==2 and hits[0]!=hits[1]:edges.append(hits)
        if edges:cuts[key].setdefault(name,[]).append(edges)
    ob.to_mesh_clear()
for key in cuts:
    assert {'tray','board','mask'}<=cuts[key].keys()
assert {'spring','terminal','gold'}<=cuts['spring'].keys()
assert {'post','screw','lid'}<=cuts['mount'].keys()
(root/'validation/mesh-sections-v4.json').write_text(json.dumps(cuts,separators=(',',':'))+'\n')
