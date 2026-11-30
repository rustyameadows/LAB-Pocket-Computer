"""Check neighboring R4 moving caps using its released smooth-key mesh. Units are mm."""
from pathlib import Path
import json
import sys
import manifold3d as m
import numpy as np
import trimesh

mesh=trimesh.load_mesh(sys.argv[1])
assert mesh.is_volume and mesh.is_watertight
cap=m.Manifold(m.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
assert cap.status()==m.Error.NoError
cap=cap.rotate((180,0,0)).translate((0,0,7.75))
def key(x,y,stroke=0,dx=0,dy=0,rx=0,ry=0,shape=cap):
    return shape.translate((0,0,-5.089)).rotate((rx,ry,0)).translate((x+dx,y+dy,5.089-stroke))
def inspect(a,b):
    hit=max(0,(a^b).volume())
    return {'gap_mm':round(a.min_gap(b,15),4), 'overlap_mm3':round(hit,6)}
px,py=12.386,13.5
measurements={}
for label,x,y in [('side',px,0),('row',0,py)]:
    measurements[label+'_rest']=inspect(key(0,0),key(x,y))
    measurements[label+'_one_down']=inspect(key(0,0,.45),key(x,y))
    # Sample two adjacent keys, both depressed and shifted 0.10 mm toward each other.
    sx,sy=(1,0) if x else (0,1)
    for angle in (0,1.3):
        measurements[f'{label}_both_down_inward_{angle:.1f}deg']=inspect(
            key(0,0,.45,.1*sx,.1*sy,-angle*sy,angle*sx),
            key(x,y,.45,-.1*sx,-.1*sy,angle*sy,-angle*sx))
# Clip only the two outer flange tips in a disposable clearance gauge.
trimmed=cap ^ m.Manifold.cube((11.60,30,20)).translate((-5.80,-15,-1))
assert cap.volume()>trimmed.volume()>0
measurements['trial_11.60_flange_side_rest']=inspect(trimmed,trimmed.translate((px,0,0)))
measurements['trial_11.60_flange_side_both_down_inward_1.3deg']=inspect(
    key(0,0,.45,.1,0,0,1.3,trimmed),key(px,0,.45,-.1,0,0,-1.3,trimmed))
result={'pitch_xy':[px,py],'smooth_cap_mesh':Path(sys.argv[1]).name,'pairs':measurements,
        'scope':'Discrete imposed poses of neighboring existing R4 caps; this study does not model tighter guides, manufacturing process, or physical key feel.'}
Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(measurements,indent=2))
