"""Probe the persisted print bodies and all three canonical R4 contact bases."""
from pathlib import Path
import json,sys
import numpy as np
import manifold3d as m
import trimesh as tm
repo,out,work=[Path(p).resolve() for p in sys.argv[1:]]
def load(path):
    mesh=tm.load_mesh(path)
    return m.Manifold(m.Mesh(np.float32(mesh.vertices),np.uint32(mesh.faces)))
def top(part,x,y):
    return round(max(h.position[2] for h in part.ray_cast((x,y,16),(x,y,-1))),3)
f,r=[load(out/f"LAB-40-R4-{side}-dummy-r1.stl") for side in ("front","rear")]
sites=json.loads((work/"geom.json").read_text())
def front(ref): x,y=sites[ref]["xy"];return x-61,192-y
def rear(ref): x,y=sites[ref]["xy"];return 141-x,192-y
h={n:top(f,*front("SW"+str(n))) for n in range(1,21)}
assert min(h.values())>4.8 and max(h.values())<5.2,h
assert top(f,40,192-68.235)==5.410
assert top(r,40,192-68.235)>6.3
for ref in ("H901","H902"):
    x,y=rear(ref)
    assert abs(top(r,x,y)-1.80)<.005 and abs(top(r,x+1.1,y)-3.30)<.005
for ref in ("J901","J902","J903","J904","J915","J916"):
    assert abs(top(r,*rear(ref))-2.30)<.005
fits={}
for kind in ("jauch","adafruit328","batteryspace"):
    path=repo/f"hardware/rev-4/main-40-solid-posts-r4/mechanical/{kind}-contact-base-r4.stl"
    base=load(path).translate((40,69,.80))
    intersection=r^base
    fits[kind]=round(max(0,intersection.volume()),5)
    if fits[kind]>.002:
        print("interference",kind,intersection.bounding_box(),fits[kind],flush=True)
report={"front_keys_seam_to_top_mm":h,"panel_face_from_seam_mm":top(f,40,192-68.235),
        "rear_camera_tip_from_seam_mm":top(r,40,192-68.235),"rear_post_depth_mm":1.50,
        "rear_print_to_current_base_intersection_mm3":fits}
(work/"fit.json").write_text(json.dumps(report,indent=2)+"\n")
assert max(fits.values())<.002,fits
