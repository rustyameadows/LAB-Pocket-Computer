"""Check finished assembly's two case halves against board components and insulated harnesses."""
import json
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def inspect(root,size,kind):
    s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    def tree(o):
        ob=o.evaluated_get(dg);m=ob.to_mesh()
        if not m:return None
        vs=[ob.matrix_world@v.co for v in m.vertices]
        faces=[p.vertices[:] for p in m.polygons];result=BVHTree.FromPolygons(vs,faces);ob.to_mesh_clear();return result
    case={n:tree(bpy.data.objects[kind+' '+n]) for n in ('tray','lid')}
    unexpected=[]; bearing=[];lengths={}
    for o in s.objects:
        if o.hide_render or any(c.hide_render for c in o.users_collection):continue
        if o.name.startswith(('Insulated factory','Factory insulated PH')):
            lengths[o.name]=round(sum(p.calc_length(resolution=48) for p in o.data.splines),2)
        if o.type not in ('MESH','CURVE') or o.name in (kind+' tray',kind+' lid'):continue
        if o.name.startswith(('Pan head','Metric shank','Captive M2','Studio','LAB-')):continue
        corners=[o.matrix_world@Vector(v) for v in o.bound_box]
        if max(v.z for v in corners)<.001 or min(v.x for v in corners)>32 or max(v.x for v in corners)<-32:continue
        geo=tree(o)
        if not geo:continue
        for name,housing in case.items():
            if housing.overlap(geo):
                (bearing if o.name.startswith(('Blind threaded boss','Flush upper screw head','Underside screw head')) or ('soldermask' in o.data.name.lower() and name=='tray') else unexpected).append([name,o.name])
    if unexpected:
        origin=Vector((0,s['board_mid_y_mm']-123.0,0))
        for name,obj in unexpected:
            o=bpy.data.objects[obj];geo=tree(o);ob=o.evaluated_get(dg);m=ob.to_mesh()
            hits={j for i,j in case[name].overlap(geo)}
            pts=[(ob.matrix_world@m.polygons[j].center-origin) for j in hits]
            print('Contact area',obj,o.data.name,[[round(min(v[i] for v in pts),2),round(max(v[i] for v in pts),2)] for i in range(3)])
            ob.to_mesh_clear()
    lens = bpy.data.objects['Lens pupil'].matrix_world.translation
    display = bpy.data.objects['LCD active image'].matrix_world.translation
    offset = (lens.xy-display.xy).length
    assert offset < .001, (lens,display)
    result={'lens_to_active_display_center_xy_mm':round(offset,6),'case_intersections':unexpected,'mount_seating_faces':bearing,'modeled_lead_centerline_mm':lengths}
    (root/'validation'/f'assembly-{size}-{kind}-v4.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Assembly check',result)
    assert not unexpected,unexpected
