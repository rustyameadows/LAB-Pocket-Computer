"""Run on LAB-40-installed-v4.blend with -- output-directory [check|photos]."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
root=Path(__file__).resolve().parent
arg=sys.argv[sys.argv.index('--')+1:]
output=Path(arg[0]).resolve()
run=arg[1] if len(arg)>1 else 'photos'
study=root.parent/'hidden-mount-study-r1'
# Build the exact same bonded carrier, film and panel as the approved hidden-mount study.
scene_script=study/'mount-study-r1.py'
sys.argv=['blender','--',str(study/'cradle-study-r1.stl'),str(output)]
exec(compile(scene_script.read_text().split('for name,aim,eye,span,dims in ')[0],str(scene_script),'exec'))
for collection in bpy.data.collections:
    if 'optional' in collection.name.lower():collection.hide_render=True
print('SCENE COLLECTIONS',[(c.name,c.hide_render) for c in bpy.data.collections],flush=True)
off=s['board_mid_y_mm']-68.235
host=[o for o in s.objects if o.type in ('MESH','CURVE') and not o.hide_render and
      not any(c.hide_render for c in o.users_collection) and o not in studio]
def mat(name,col,rough,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*col,1);shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal
    return m
coral=mat('Warm coral satin',(.65,.19,.115),.43)
opal=mat('Ivory satin wave',(.81,.79,.70),.32)
metal=mat('Magnet nickel',(.66,.68,.70),.23,.88)
shim=mat('Brushed mild steel',(.43,.46,.47),.38,.82)
adh=mat('Adhesive',(.12,.11,.09),.7)
target_objs=[];magnet_objs=[]
for item in json.loads((root/'checks/nominal-fit-r1.json').read_text())['locations']:
    x,y,z=item['strike']
    for name,h,z0,material in [('Steel landing',.50,z,shim),('Landing adhesive',.17,1.6,adh)]:
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y+off,z0+h/2))
        o=bpy.context.object;o.name=name;o.dimensions=(2,6,h);o.data.materials.append(material)
        target_objs.append(o)
    x,y,z=item['magnet']
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1.5,depth=2,location=(x,y+off,z+1))
    o=bpy.context.object;o.name='Pocketed magnet';o.data.materials.append(metal);magnet_objs.append(o)
frames={}
for variant,material in [('flat',coral),('sculpted',opal)]:
    bpy.ops.wm.stl_import(filepath=str(root/f'cad/LAB-40-{variant}-mounted-r1.stl'))
    o=bpy.context.object;o.name=variant+' removable frame';o.location.y=off;o.data.materials.append(material)
    if variant=='sculpted':
        import bmesh
        bm=bmesh.new();bm.from_mesh(o.data)
        for f in bm.faces:f.smooth=True
        for e in bm.edges:
            if e.is_manifold:e.smooth=e.calc_face_angle(0)<.49
        bm.to_mesh(o.data);bm.free()
    frames[variant]=o
bpy.context.view_layer.update()
if run=='check':
    def corners(o):return [o.matrix_world@Vector(p) for p in o.bound_box]
    def space(vs):return [(min(p[i] for p in vs),max(p[i] for p in vs)) for i in range(3)]
    collisions={};tested={}
    for name,o in frames.items():
        ft,fv=geometry(o);bounds=space(fv);hits=[];tested[name]=[]
        for h in host:
            hb=space(corners(h))
            if any(a[1]<b[0] or b[1]<a[0] for a,b in zip(bounds,hb)):continue
            ht,hv=geometry(h)
            if not ht:continue
            tested[name].append(h.name)
            n=len(ft.overlap(ht))
            if n:hits.append([h.name,n])
            else:
                pos=hv[0];hit,normal,*_=ft.find_nearest(pos)
                if hit is not None and (pos-hit).dot(normal)<-.006:hits.append([h.name,'contained'])
        collisions[name]=hits
    (root/'checks/populated-host-r1.json').write_text(json.dumps({'tested':tested,'intersections':collisions},indent=2)+'\n')
    print('POPULATED FIT',collisions,flush=True)
    if any(collisions.values()):raise RuntimeError(collisions)
else:
    def shot(label,aim,direction,span,w,h):
        back=Vector(direction).normalized();right=Vector((0,1,0)).cross(back).normalized()
        up=back.cross(right).normalized()
        cam.rotation_euler=Matrix((right,up,back)).transposed().to_quaternion().to_euler()
        cam.location=Vector(aim)+back*300;cam.data.type='ORTHO';cam.data.ortho_scale=span;cam.data.dof.use_dof=False
        s.render.resolution_x=w;s.render.resolution_y=h
        s.render.filepath=str(output/f'LAB-40-{label}-swap-r1.jpg')
        bpy.ops.render.render(write_still=True)
    s.cycles.samples=56;s.render.threads=14
    floor=bpy.data.objects['Studio floor']
    floor.data.materials.clear();floor.data.materials.append(mat('Warm grey studio',(.19,.18,.17),.83))
    for name in ('flat','sculpted'):
        for k,obj in frames.items():obj.hide_render=k!=name
        shot(name+'-installed',(0,6,1),(.29,-.36,1.46),178,850,1260)
        shot(name+'-face',(0,off,4),(.11,-.21,1.55),104,960,960)
        shot(name+'-edge',(21,18,4.55),(.88,-1.12,.64),95,1000,680)
    for o in frames.values():o.hide_render=True
    for o in magnet_objs:o.hide_render=True
    shot('bare',(0,off,3.5),(.12,-.26,1.6),102,990,910)
    # Lift in Z only. Board lands and the carrier stay exactly in place.
    frames['sculpted'].hide_render=False;frames['sculpted'].location.z+=19
    for o in magnet_objs:o.hide_render=False;o.location.z+=19
    shot('lifted',(0,off,8),(.54,-1.6,.68),111,1100,760)
