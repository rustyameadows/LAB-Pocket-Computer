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
for item in json.loads((root.with_name('swap-frames-r1')/'checks/nominal-fit-r1.json').read_text())['locations']:
    x,y,z=item['strike']
    for name,h,z0,material in [('Steel landing',.50,z,shim),('Landing adhesive',.17,1.6,adh)]:
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y+off,z0+h/2))
        o=bpy.context.object;o.name=name;o.dimensions=(2,6,h);o.data.materials.append(material)
        target_objs.append(o)
    x,y,z=item['magnet']
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1.5,depth=2,location=(x,y+off,z+1))
    o=bpy.context.object;o.name='Pocketed magnet';o.data.materials.append(metal);magnet_objs.append(o)
frames={}
for variant,material in [('sculpted',opal)]:
    bpy.ops.wm.stl_import(filepath=str(root/'cad/LAB-40-sculpted-wave-mounted-r3.stl'))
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
    def inside_closed_accessory(tree, point):
        # In the open window a nearest-face normal can point away from the query.
        # Ray parity tests the closed volume even around the rolled-under rim.
        votes=[]
        for direction in [(0.027,.039,1),(.92,-.23,.14),(-.15,1,.019)]:
            v=Vector(direction).normalized(); origin=point.copy();n=0
            for _ in range(60):
                hit,_,_,_=tree.ray_cast(origin,v,230)
                if hit is None:break
                n+=1;origin=hit+v*.0005
            votes.append(n%2)
        return sum(votes)>=2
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
            elif inside_closed_accessory(ft,hv[0]):hits.append([h.name,'contained'])
        collisions[name]=hits
    (root/'checks/populated-host-r3.json').write_text(json.dumps({'tested':tested,'intersections':collisions},indent=2)+'\n')
    print('POPULATED FIT',collisions,flush=True)
    if any(collisions.values()):raise RuntimeError(collisions)
else:
    import math
    wave=frames['sculpted']
    s.render.threads=14;s.cycles.samples=40;s.render.use_file_extension=True
    floor=bpy.data.objects['Studio floor'];floor.data.materials.clear()
    floor.data.materials.append(mat('Warm grey studio',(.19,.18,.17),.83))
    def shot(name,aim,eye,span,size,up=(0,0,1)):
        n=Vector(eye).normalized();right=Vector(up).cross(n).normalized()
        top=n.cross(right).normalized()
        cam.rotation_euler=Matrix((right,top,n)).transposed().to_quaternion().to_euler()
        cam.location=Vector(aim)+n*300;cam.data.type='ORTHO';cam.data.ortho_scale=span
        cam.data.dof.use_dof=False
        s.render.resolution_x,s.render.resolution_y=size
        s.render.filepath=str(output/(name+'.jpg'));bpy.ops.render.render(write_still=True)
    def orbit(angle,elev):
        a,e=map(math.radians,(angle,elev))
        return (math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))
    center=(0,off-1.6,5.2)
    def floating():
        keep={wave,*magnet_objs}
        for o in s.objects:
            if o not in keep and o.type not in ('LIGHT','CAMERA'):o.hide_render=True
    if run=='review':
        s.cycles.samples=8
        for i in range(8):
            shot(f'trial-{i}',center,orbit(i*45,16),137,(650,355))
        shot('trial-above',center,(0,0,1),106,(615,615),(0,1,0))
        floating()
        shot('trial-under',center,orbit(22,-32),128,(620,440))
    elif run=='orbit':
        s.cycles.samples=16
        for i in range(72):
            a=360*i/72
            shot(f'orbit-{i:03}',center,orbit(a,23+5*math.cos(math.radians(2*a))),139,(844,572))
    elif run=='views':
        for label,a in [('keypad',0),('lower-right',45),('right',90),('upper-right',135),
                          ('top',180),('upper-left',225),('left',270),('lower-left',315)]:
            shot('LAB-40-wave-'+label+'-r3',center,orbit(a,15),137,(990,580))
        shot('LAB-40-wave-installed-r3',(0,6,1),(.29,-.36,1.46),178,(850,1260),(0,1,0))
        shot('LAB-40-wave-face-r3',center,(0,0,1),106,(1000,1000),(0,1,0))
        shot('LAB-40-wave-corner-r3',(31.5,off-39.5,4.4),orbit(35,21),42,(1100,770))
        shot('LAB-40-wave-hem-r3',(7,off-43,4),orbit(-9,11),80,(1100,645))
        floating()
        shot('LAB-40-wave-under-r3',center,orbit(20,-57),118,(990,760))
        shot('LAB-40-wave-underside-r3',center,(0,0,-1),108,(920,920),(0,1,0))
