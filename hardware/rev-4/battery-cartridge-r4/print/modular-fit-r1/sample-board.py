"""Sample only the permanently populated 4-inch V4 host, in front-view coordinates."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
length=s['board_height_mm']
assert abs(length-163.765)<.001
graph=bpy.context.evaluated_depsgraph_get()
verts,faces,names=[],[],[]
for ob in s.objects:
    if ob.type not in ('MESH','CURVE'):continue
    collection=ob.users_collection[0].name
    onboard=collection.startswith(('01 ·','02 ·','08 ·'))
    battery_interface=ob.name.startswith(('Blind threaded boss','SMT mount land','Spring solder land','Harwin free'))
    if not (onboard or battery_interface):continue
    if ob.hide_render and not ob.name.startswith('Harwin free'):continue
    if ob.data.name.startswith('LAB-Pocket-S31'):continue  # The true board outline is cut separately.
    evaluated=ob.evaluated_get(graph)
    mesh=evaluated.to_mesh()
    mesh.calc_loop_triangles()
    idx=len(verts)
    for v in mesh.vertices:
        p=evaluated.matrix_world@v.co
        verts.append((-p.x,p.y,-p.z))  # Installed file is stored rear-up.
    faces.extend(tuple(idx+k for k in tri.vertices) for tri in mesh.loop_triangles)
    names.append(ob.name)
    evaluated.to_mesh_clear()
assert 'OV5640 autofocus housing' in names and 'Lens face' in names and sum(x.startswith('Harwin free') for x in names)==4
assert not any('jauch' in x.lower() for x in names)
tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
width=80
for side,sign in [('front',1),('rear',-1)]:
    xs=np.linspace(-width/2,width/2,801)
    ys=np.linspace(-length/2,length/2,1639)
    h=np.full((len(ys),len(xs)),.8,np.float32)
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            p,_,_,_=tree.ray_cast((x,y,sign*20),(0,0,-sign),40)
            if p is not None:h[j,i]=max(.8,sign*(p.z-.8))
    np.save(out/(side+'.npy'),h)
    print(side,h.max(),flush=True)
