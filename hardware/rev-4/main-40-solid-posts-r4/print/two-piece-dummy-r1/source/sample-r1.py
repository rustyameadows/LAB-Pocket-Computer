"""Run in Blender after exporting the R4 KiCad board to host-r4.glb and extracting geom.json."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

work,repo=(Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:])
r4=repo/"hardware/rev-4/main-40-solid-posts-r4"
baseline=repo/"hardware/rev-4/main-40-m2-r3/source/camera-post-review-r1/render-r1.py"
scene=baseline.read_text().split("# Studio.")[0].replace("host-r3.glb","host-r4.glb").replace("LAB-40-M2-r3","LAB-40-solid-posts-r4")
exec(compile(scene,str(baseline),"exec"))
# These hardware envelopes are constructed separately with the correct print openings and seats.
overrides={"SW21","H901","H902","J901","J902","J903","J904","J915","J916"}
verts=[];faces=[]
graph=bpy.context.evaluated_depsgraph_get()
for ob in s.objects:
    if ob.type!="MESH":continue
    ref=ob.get("ref",ob.name.split(" ")[0])
    if ref in overrides:continue
    ev=ob.evaluated_get(graph); mesh=ev.to_mesh()
    mesh.calc_loop_triangles(); start=len(verts)
    verts.extend(tuple(ev.matrix_world@v.co) for v in mesh.vertices)
    faces.extend(tuple(start+n for n in tri.vertices) for tri in mesh.loop_triangles)
    ev.to_mesh_clear()
tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
# Origin for the STL is the front-view lower left. The seam is half-way through 1.60 mm FR4.
for face,sign in (("front",1),("rear",-1)):
    height=np.full((1639,801),.8,np.float32)
    for j,py in enumerate(np.linspace(0,163.765,1639)):
        gy=py-113.2
        for i in range(801):
            hit,_,_,_=tree.ray_cast((i/10-40,gy,sign*18),(0,0,-sign),36)
            if hit is not None:height[j,i]=max(.8,sign*(hit.z-.8))
    np.save(work/(face+".npy"),height)
    print(face,float(height.max()),flush=True)
