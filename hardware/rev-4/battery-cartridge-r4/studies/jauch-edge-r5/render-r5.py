"""Blender: open LAB-40-installed-v4.blend, run with -- DIRECTORY CONCEPT."""
import sys,runpy
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector,Matrix

out,kind,pack=sys.argv[sys.argv.index('--')+1:]
out=Path(out)
surface=runpy.run_path(str(Path(pack)/'studies/jauch-edge-wrap-r2/edge-relief-r2.py'))
style_surface=runpy.run_path(str(Path(__file__).with_name('surface-r5.py')))
prior=surface['recipe'](Path(pack)/'studies/jauch-landscape-lids-r1')
s=bpy.context.scene
stock=bpy.data.objects['jauch lid']
origin=stock.location.copy()
def replacement(name):
    stock_part=bpy.data.objects['jauch '+name]
    stock_part.hide_render=True
    bpy.ops.wm.stl_import(filepath=str(out/f'LAB-40-Jauch-{kind}-{name}-r5.stl'))
    part=bpy.context.object
    part.name='Revised '+name;part.location=origin
    mesh=bmesh.new();mesh.from_mesh(part.data)
    for face in mesh.faces:face.smooth=True
    for e in mesh.edges:
        if e.is_manifold:e.smooth=e.calc_face_angle(0)<.48
    mesh.to_mesh(part.data);mesh.free()
    if name=='lid':
        # Long triangles on the perfectly flat screw land can interpolate
        # bevel normals into its middle. Give that plane its actual CAD normal.
        geo=part.data
        normals=np.zeros((len(geo.loops),3),dtype=np.float32)
        pos=np.empty(len(geo.vertices)*3,dtype=np.float32)
        geo.vertices.foreach_get('co',pos)
        cx,cy,cz=pos.reshape(-1,3).T
        ring=(abs(cz-13.30)<.0001)&(cy < -38)&(abs(cx)<25)
        for face in geo.polygons:
            if face.normal.z>.98:
                for idx,vert in zip(face.loop_indices,face.vertices):
                    if ring[vert]:
                        normals[idx]=(0,0,1)
        geo.normals_split_custom_set(normals.tolist())
    return part
lid=replacement('lid')
tray=replacement('tray')

# The screw head face and its shank translate together to the new seating planes.
for o in s.objects:
    if o.name.startswith(('Flush upper screw head','Mount shank')):
        o.location.z+=.05
    elif o.name.startswith(('Underside screw head','Closure shank')):
        o.location.z-=.31
bpy.context.view_layer.update()

def satin(name,rgb,roughness):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=roughness
    return mat
lid.data.materials.append(satin('Pistachio satin',(.30,.54,.32),.42))
tray.data.materials.clear()
tray.data.materials.append(satin('Sage lower shell',(.21,.37,.24),.43))
# Conform the original capacity and wordmark to the real lid surface.
marks=[]
deps=bpy.context.evaluated_depsgraph_get()
for name in ('LAB  /  POCKET','4820 mAh    /    1S'):
    old=bpy.data.objects[name]
    geom=bpy.data.meshes.new_from_object(old.evaluated_get(deps))
    copy=bpy.data.objects.new('Printed '+name,geom);s.collection.objects.link(copy)
    old.hide_render=True;marks.append(copy)
    bm=bmesh.new();bm.from_mesh(geom)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    for _ in range(3):
        edges=[e for e in bm.edges if e.calc_length()>.65]
        if not edges:break
        bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    for v in bm.verts:
        pt=old.matrix_world@v.co
        rise=style_surface['crest'](kind,np.asarray(pt.x-origin.x),np.asarray(pt.y-origin.y),surface,prior)
        pt.z+=float(rise)+.024;v.co=pt
    bm.to_mesh(geom);bm.free()
    geom.materials.clear()
    geom.materials.append(satin('Subtle pack print',(.14,.25,.18),.56))

floor=bpy.data.objects['Studio floor']
floor.data.materials.clear()
floor.data.materials.append(satin('Blue grey sweep',(.038,.079,.097),.81))
for o in s.objects:
    if o.type=='LIGHT':o.hide_render=True
def area(name,pos,aim,power,size,rgb):
    data=bpy.data.lights.new(name,'AREA');data.shape='DISK';data.size=size;data.energy=power;data.color=rgb
    obj=bpy.data.objects.new(name,data);s.collection.objects.link(obj)
    obj.location=pos;obj.rotation_euler=(Vector(aim)-obj.location).to_track_quat('-Z','Y').to_euler()
area('Raking softbox',(-105,32,77),origin,445000,68,(1,.94,.83))
area('Satin fill',(92,-80,96),origin,62000,90,(.78,.89,1))
area('Back light',(34,91,70),origin,125000,66,(.80,.97,1))
area('Camera fill',(25,-120,134),origin,35000,92,(1,1,1))
s.view_settings.exposure=-.55
s.render.engine='CYCLES';s.cycles.samples=96;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=16
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
s.render.resolution_percentage=100
cam=s.camera
def photograph(tag,aim,vector,scale,size,up):
    eye=Vector(vector).normalized();right=Vector(up).cross(eye).normalized()
    vertical=eye.cross(right).normalized()
    cam.rotation_euler=Matrix((right,vertical,eye)).transposed().to_quaternion().to_euler()
    cam.location=Vector(aim)+eye*275;cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.data.dof.use_dof=False
    s.render.resolution_x,s.render.resolution_y=size
    s.render.filepath=str(out/f'LAB-40-Jauch-{kind}-{tag}-r5.jpg')
    bpy.ops.render.render(write_still=True)
photograph('mounted',(0,-1.,3.6),(.56,-.66,1.30),173,(920,1010),(0,1,0))
photograph('mounted-rear',(0,-1.,3.6),(0,0,1),174,(770,1190),(0,1,0))
photograph('mounted-reverse',(0,-1.,4.0),(-.93,.46,.74),202,(1240,760),(0,0,1))
# Both following views are of the actual lid, tray, mounting screws and wordmark.
keep=[lid,tray,*marks,floor]
for ob in s.objects:
    if ob.type in ('MESH','FONT','CURVE') and ob not in keep and not ob.name.startswith(('Flush upper screw head','Mount shank')):
        ob.hide_render=True
floor.location.z=.035
photograph('low',(0,origin.y,8.2),(.91,-.37,.49),126,(1160,640),(0,0,1))
photograph('end',(0,origin.y-44.,9.),(.15,-1.0,.33),78,(1040,465),(0,0,1))
photograph('reverse',(0,origin.y,8.2),(-.83,.55,.90),132,(1100,745),(0,0,1))
photograph('screw',(0,origin.y-42,12.),(.30,-.36,1.05),30,(850,470),(0,1,0))
# Plain backdrop in the true side elevation makes the profile easy to trace.
floor.hide_render=True
nodes=s.world.node_tree.nodes;links=s.world.node_tree.links
world_out=next(n for n in nodes if n.type=='OUTPUT_WORLD')
ambient=world_out.inputs['Surface'].links[0].from_socket
backdrop=nodes.new('ShaderNodeBackground')
backdrop.inputs['Color'].default_value=(.068,.14,.16,1)
rays=nodes.new('ShaderNodeLightPath')
mix=nodes.new('ShaderNodeMixShader')
links.new(rays.outputs['Is Camera Ray'],mix.inputs[0]);links.new(ambient,mix.inputs[1])
links.new(backdrop.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],world_out.inputs['Surface'])
photograph('profile',(0,origin.y,8.4),(1,0,0),114,(1120,290),(0,0,1))
