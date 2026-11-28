"""Check exported meshes for closed shells, accidental loose fragments and repeatable bounds."""
from pathlib import Path
from collections import defaultdict,Counter
import json,struct
root=Path(__file__).resolve().parents[1]
data={}
for stl in sorted((root/'mechanical').glob('*.stl')):
 b=stl.read_bytes(); n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+50*n
 verts={};faces=[];edges=defaultdict(list)
 for i in range(n):
  t=struct.unpack_from('<12fH',b,84+i*50); ids=[]
  for k in [3,6,9]:
   v=tuple(round(a,5) for a in t[k:k+3]);ids.append(verts.setdefault(v,len(verts)))
  faces.append(ids)
  for j in range(3):edges[tuple(sorted((ids[j],ids[(j+1)%3])))].append(i)
 adj=[set() for _ in faces]
 for ff in edges.values():
  for a in ff:adj[a].update(ff)
 unvisited=set(range(n));components=[]
 while unvisited:
  seed=unvisited.pop();pending=[seed];c=1
  while pending:
   todo=adj[pending.pop()] & unvisited;unvisited-=todo;c+=len(todo);pending.extend(todo)
  components.append(c)
 errors=sum(len(f)!=2 for f in edges.values());coords=list(zip(*verts))
 data[stl.name]={'triangles':n,'connected_shells':sorted(components,reverse=True),'nonmanifold_edges':errors,
                 'bounds_mm':[[round(min(a),3),round(max(a),3)] for a in coords]}
 print(stl.name,components,errors,data[stl.name]['bounds_mm'])
(root/'validation/mesh-check-v2.json').write_text(json.dumps(data,indent=2)+'\n')
assert all(len(v['connected_shells'])==1 and not v['nonmanifold_edges'] for v in data.values())
