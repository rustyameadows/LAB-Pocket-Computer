"""Test connector and card envelopes against the revision-specific mechanical meshes."""
from pathlib import Path
import sys,json
import trimesh as t
import manifold3d as m
import numpy as np
r,out=map(Path,sys.argv[1:3]);r=r/'hardware/rev-4'
def solid(p):
 mesh=t.load_mesh(p,process=True)
 return m.Manifold(m.Mesh(np.asarray(mesh.vertices,dtype=np.float32),np.asarray(mesh.faces,dtype=np.uint32)))
def block(x0,y0,z0,x1,y1,z1):
 return m.Manifold.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))
# Pack-local coordinates: x = rear x - 40, y = 94.765 - rear y, z outward.
pieces={'port A conservative box':block(-40,94.765-66.21,0,-33.375,94.765-52.32,3.45),'port B conservative box':block(33.375,94.765-66.21,0,40,94.765-52.32,3.45),
        'left plug approach':block(-55,94.765-66.015,0,-39.275,94.765-52.515,3.45),'right plug approach':block(39.275,94.765-66.015,0,55,94.765-52.515,3.45),
        'LS2 courtyard':block(-6.60,94.765-31.30,0,12.2,94.765-17.5,5.0)}
files=list((r/'battery-cartridge-r7/mechanical').glob('*-base-r7.stl'))+list((r/'battery-cartridge-r10/mechanical').glob('*recess-r10.stl'))
checks={}
margins={}
for f in files:
 part=solid(f);assert part.status()==m.Error.NoError
 slab=block(-40,94.765-66.21,0,40,94.765-52.32,3.45)
 clipped=part^slab
 if not clipped.is_empty():
  xmin,_,_,xmax,_,_=clipped.bounding_box()
  margins[f.name]={'port A lateral gap mm':round(xmin+33.375,3),'port B lateral gap mm':round(33.375-xmax,3)}
 checks[f.name]={k:round((part^v).volume(),6) for k,v in pieces.items()}
# Native carrier STL uses the same XY as KiCad, z origin at back of 1.60 mm PCB.
front=r/'battery-cartridge-r4/studies/screen-posts-r1/models'
for name in ['carrier','steel-posts','flush-screws']:
 part=solid(front/f'LAB-40-{name}-native-r1.stl')
 # Body, card and placement tolerance consolidated for the seated test.
 checks['screen '+name]={'seated microSD assembly':round((part^block(141-75.9,28.235+51.65,1.6,141-59.45,28.235+65.35,1.6+1.77)).volume(),6)}
(out/'validation/mesh-fit-r1.json').write_text(json.dumps({'intersection_mm3':checks,'lateral_gap_mm':margins},indent=2)+'\n')
assert all(abs(v)<.00001 for row in checks.values() for v in row.values())
print({a:{k:v for k,v in b.items() if v>1e-5} for a,b in checks.items()})
