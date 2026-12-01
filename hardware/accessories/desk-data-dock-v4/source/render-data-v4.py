"""Run in the 4-inch installed Blender scene. Arguments are V3 KiCad export directory, V4 scratch, rev-4 source assets."""
import ast,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
fit,parts,assets=map(lambda v:Path(v).resolve(),sys.argv[-3:])
old=r.parent/'desk-charge-dock-v3/source/render-v3.py'
s=old.read_text().replace("rev=r.parents[1]/'rev-4'","rev=assets").replace("tmp=Path(sys.argv[-1]).resolve()","tmp=fit").replace("desk-dock-fit-body-v3.stl","desk-data-dock-fit-body-v4.stl")
for file in ('pads','leaves-free','leaves-seated','strip'):
    s=s.replace("tmp/'"+file+".stl'","parts/'"+file+".stl'")
s=s.replace("+'-v3.jpg'","+'-v4.jpg'")
tree=ast.parse(s)
prefix=[]
for stmt in tree.body:
    if isinstance(stmt,ast.Assign) and ast.unparse(stmt.targets[0])=='free.hide_render':break
    prefix.append(stmt)
ns=dict(__file__=__file__,fit=fit,parts=parts,assets=assets)
exec(compile(ast.Module(body=prefix,type_ignores=[]),str(old),'exec'),ns)
g=ns
for o in g['cord']:o.hide_render=True
g['free'].hide_render=True
pose=g['pose']; lift=pose@g['T']((0,0,22))@pose.inverted()
for o in g['device']:o.matrix_world=lift@o.matrix_world
g['photo']('keypad-contacts',(0,0,52),(0,-1,.21256),87,1120,648)
for o in g['device']:o.hide_render=True
g['seated'].hide_render=True;g['free'].hide_render=False
g['photo']('four-springs',(0,-4,19.5),(.16,1.25,.97),60,1120,650)
