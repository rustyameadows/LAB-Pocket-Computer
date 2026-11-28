"""Build and check two outward-only reliefs on the actual V4 Jauch lid.
Usage: python build-lids-r1.py V4_MECHANICAL_DIRECTORY OUTPUT_DIRECTORY
"""
from pathlib import Path
import json,runpy,sys
import manifold3d as m
import numpy as np
import trimesh as tr

surface=runpy.run_path(str(Path(__file__).with_name('relief-r1.py')))
height=surface['height']
top=surface['TOP']
skin=surface['OUTER_SKIN']
mechanical,out=map(Path,sys.argv[1:])

def solid(path):
    mesh=tr.load_mesh(path,process=True)
    assert mesh.is_watertight and mesh.is_winding_consistent
    body=m.Manifold(m.Mesh(np.array(mesh.vertices,np.float32),np.array(mesh.faces,np.uint32)))
    assert body.status()==m.Error.NoError and len(body.decompose())==1
    return body

def below(s,z):
    return s.trim_by_plane((0,0,-1),-z)

stock=solid(mechanical/'jauch-lid-v4.stl')
tray=solid(mechanical/'jauch-tray-v4.stl')
dummy=solid(mechanical/'jauch-dummy-v4.stl')
sampled=stock.refine_to_length(.62)
out.mkdir(exist_ok=True,parents=True)
for kind in ('hills','dunes'):
    def displace(points):
        p=np.array(points,copy=True)
        f=surface['ease']((p[:,2]-skin)/(top-skin))
        p[:,2]+=height(kind,p[:,0],p[:,1])*f
        return p
    body=sampled.warp_batch(displace)
    body=body.simplify(.0001)
    mesh=body.to_mesh()
    obj=tr.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True)
    path=out/f'LAB-40-Jauch-{kind}-lid-r1.stl'
    obj.export(path)
    result=solid(path)
    bounds=np.asarray(result.bounding_box())
    ref=np.asarray(stock.bounding_box())
    assert np.allclose(bounds[:5],ref[:5],atol=.008)
    # Two directions detect both extra material and lost material at the mating face.
    def difference(a,b):
        return abs((a-b).volume())+abs((b-a).volume())
    interior=difference(below(result,skin-.002),below(stock,skin-.002))
    seats=[]
    for x,y in surface['MOUNTS']:
        tool=m.Manifold.cylinder(24,4.12,4.12,96).translate((x,y,-2))
        seats.append(difference(result ^ tool,stock ^ tool))
    overlaps=[abs((result ^ s).volume()) for s in (tray,dummy)]
    assert max([interior,*seats,*overlaps])<.015,(interior,seats,overlaps)
    data={'footprint_mm':[round(bounds[3]-bounds[0],3),round(bounds[4]-bounds[1],3)],
          'peak_above_pcb_mm':round(bounds[5],3),'rise_over_v4_mm':round(bounds[5]-ref[5],3),
          'added_volume_cm3':round((result.volume()-stock.volume())/1000,3),
          'mating_and_cavity_difference_mm3':round(interior,8),'screw_seat_differences_mm3':np.round(seats,8).tolist(),
          'overlap_with_v4_tray_and_max_cell_mm3':np.round(overlaps,8).tolist(),'closed_connected_solid':True}
    (out/f'LAB-40-Jauch-{kind}-fit-r1.json').write_text(json.dumps(data,indent=2)+'\n')
    print(kind,len(obj.faces),data,flush=True)
