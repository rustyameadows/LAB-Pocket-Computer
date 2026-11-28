"""Integrate the polygons at the mating plane of each exported tray, in square mm."""
from pathlib import Path
import json, math, struct
import numpy as np

root = Path(__file__).resolve().parents[1]
result = {}
for stl in sorted((root/'mechanical').glob('*-tray-v4.stl')):
    data=stl.read_bytes()
    count=struct.unpack_from('<I',data,80)[0]
    triangles=np.array([struct.unpack_from('<9f',data,96+50*i) for i in range(count)]).reshape(-1,3,3)
    plane=triangles[np.all(abs(triangles[:,:,2]-.05)<.00001,axis=1)]
    edges1=plane[:,1]-plane[:,0]
    edges2=plane[:,2]-plane[:,0]
    face_area=np.abs(np.cross(edges1,edges2)[:,2]).sum()/2
    plan_area=63.4*98-(4-math.pi)*3.6**2
    percent=100*face_area/plan_area
    assert np.abs(triangles[:,:,2].min()-.05)<.00001 and 97.5<percent<98.75
    result[stl.name]={'coplanar_area_mm2':round(float(face_area),2),
                      'plan_area_mm2':round(plan_area,2),'face_percent':round(float(percent),2)}
print(result)
(root/'validation/flat-face-v4.json').write_text(json.dumps(result,indent=2)+'\n')
