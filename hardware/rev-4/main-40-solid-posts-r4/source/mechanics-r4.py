"""Build the front carrier and verify its stack and the original closed-post pack assemblies."""
from pathlib import Path
import json, os, runpy, sys
import manifold3d as m
import numpy as np
import trimesh
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

repo, out = [Path(v).resolve() for v in sys.argv[1:]]
root = repo/"hardware/rev-4"
dest = out/"mechanical"
r7, r10, r12 = [root/f"battery-cartridge-r{n}" for n in (7,10,12)]
common = runpy.run_path(str(r7/"source/geometry-r7.py"))
read = common["load"]
arrays = runpy.run_path(str(repo/"hardware/rev-2/print/make-print-v9b.py"))["printable_arrays"]
def union(parts):
    return m.Manifold.batch_boolean(parts,m.OpType.Add)
def cylinder(x,y,bottom,top,r,rt=None):
    return m.Manifold.cylinder(top-bottom,r,r if rt is None else rt,96).translate((x,y,bottom))
def disc(x,y,r):
    return Point(x,y).buffer(r,quad_segs=32)
def rounded(x,y,w,h,r):
    return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=20)
def extrude(shape,bottom,top):
    shape=orient(shape,1)
    rings=[np.array(r.coords)[:-1] for r in (shape.exterior,*shape.interiors)]
    return m.CrossSection(rings,m.FillRule.NonZero).extrude(top-bottom).translate((0,0,bottom))
def solid_post(x,y,base):
    return cylinder(x,y,base,base+2.5,1.65)-cylinder(x,y,base+1,base+2.6,.805)
def collision(a,b):
    return round(max(0,(a^b).volume()),5)
def save(part,name):
    assert part.status()==m.Error.NoError and len(part.decompose())==1
    verts,faces=arrays(part.simplify(.0001))
    trimesh.Trimesh(verts,faces,process=False).export(dest/name)
    persisted=trimesh.load_mesh(dest/name)
    assert persisted.is_volume and persisted.is_watertight
def inherit(src,newname):
    link=dest/newname
    if not link.is_symlink():link.symlink_to(os.path.relpath(src,dest))
    assert link.resolve()==src.resolve()
front=root/"battery-cartridge-r4/studies/screen-posts-r1"
cfg=json.loads((front/"source/mount-r1.json").read_text())
outline=rounded(101,70.31,72.33,76.48,1)
rail=outline-rounded(101,70.31,67.33,71.48,.7)-box(88.2,103,113.8,112)
tabs=[]; bosses=[]; cuts=[]; posts=[]; screws=[]
# All heights are KiCad assembly coordinates. The front PCB is z=1.60.
post_top, rail_top, glass, head, length = 4.10, 4.60, 4.75, 4.60, 1.60
for site, radius, slot in zip(cfg["posts"],(1.84,1.84,2.00),(0,.18,0)):
    x,y=site["xy"]
    if site["ref"]=="H42":x+=.60
    surround=disc(x,y,2.68)
    tabs.append(unary_union([surround,disc(*site["rail"],1.8)]).convex_hull)
    bosses.append(extrude(surround,2.58,rail_top))
    def recess(z1,z2,r1,r2):
        return m.Manifold.batch_hull([cylinder(x+d,y,z1,z2,r1,r2) for d in (-slot,slot)])
    cuts.extend([recess(2.53,2.83,radius+.20,radius),recess(2.829,post_top,radius,radius)])
    # 90-degree small-head countersink. The outer relief ends below the rail datum.
    cuts.extend([cylinder(x,y,post_top-.01,rail_top+.1,.91),
                 cylinder(x,y,head-.50,head-.10,.80,1.20),
                 cylinder(x,y,head-.10,rail_top+.2,1.20)])
    screws.append(cylinder(x,y,head-length,head-.499,.80)+
                  cylinder(x,y,head-.50,head-.10,.80,1.20)+cylinder(x,y,head-.101,head,1.20))
    posts.append(solid_post(x,y,1.6))
carrier=extrude(unary_union([rail,*tabs]),3.78,rail_top)+union(bosses)
for x,y,w,h in cfg["rest_feet"]:
    carrier+=extrude(rounded(x,y,w,h,.28).intersection(outline),1.68,rail_top)
carrier-=union(cuts)
save(carrier,"screen-carrier-installed-r4.stl")
save(carrier.mirror((0,1,0)).translate((-101,70.31,0)).rotate((180,0,0)).translate((0,0,rail_top)),"screen-carrier-print-r4.stl")
placed=json.loads((out/"validation/physical-placement-r4.json").read_text())
pairs={"carrier_to_posts":collision(carrier,union(posts)),"carrier_to_screws":collision(carrier,union(screws)),
       "screws_to_closed_posts":collision(union(posts),union(screws))}
for name,path in (("flat","swap-frames-r2/cad/LAB-40-flat-mounted-r2.stl"),("wave","sculpted-wave-r5/cad/LAB-40-sculpted-wave-mounted-r5.stl")):
    frame=read(root/"battery-cartridge-r4/source"/path).mirror((0,1,0)).translate((101,68.235,0))
    pairs["carrier_to_"+name+"_frame"]=collision(carrier,frame)
def block(x,y,z,X,Y,Z):return m.Manifold.cube((X-x,Y-y,Z-z)).translate((x,y,z))
for ref,z in (("J3",3.37),("J501",3.60),("J601",3.60)):
    x,y,X,Y=placed[ref]["bounds"]
    pairs["carrier_to_"+ref]=collision(carrier,block(x,y,1.6,X,Y,z))
for name,x,y,X,Y in (("ribbon",97.7,41.235,104.3,71.235),("flare",94.5,71.235,107.5,76.985)):
    pairs["carrier_to_camera_"+name]=collision(carrier,block(x,y,2.65,X,Y,2.95))
assert max(pairs.values())<.001,pairs
engagement=round(post_top-(head-length),2)
report={"front_screw_finished_length_mm":length,"front_blind_engagement_mm":engagement,
        "front_tip_margin_mm":round(1.5-engagement,2),"front_screw_to_glass_mm":round(glass-head,2),
        "front_panel_back_above_PCB_mm":round(glass-1.60,2),"front_hardware_intersections_mm3":pairs,
        "rear":{}}
pack_posts=union([solid_post(x,y,0) for x,y in common["mounts"]])
for kind in ("jauch","adafruit328","batteryspace"):
    base=r7/"mechanical"/f"{kind}-base-r7.stl"
    inherit(base,f"{kind}-contact-base-r4.stl")
    fit=collision(pack_posts,read(base))
    assert fit<.001,(kind,fit)
    report["rear"][kind]={"post_to_base_overlap_mm3":fit}
deck=json.loads((r10/"validation/recess-fit-r10.json").read_text())["variants"]
for size in ("standard","slim"):
    for style in ("hills","dunes","triple-reed"):
        link=(r12/"mechanical"/f"LAB-40-{size}-triple-reed-shell-r12.stl" if style=="triple-reed" else
              r10/"mechanical"/f"LAB-40-{size}-{style}-recess-r10.stl")
        inherit(link,f"{size}-{style}-lid-r4.stl")
    report["rear"][size]={k:v for k,v in deck[size+"-hills"].items() if k in
                          {"mounting_screw_length_mm","nominal_thread_engagement_mm","nominal_blind_tip_margin_mm"}}
inherit(r10/"mechanical/LAB-40-starter-insert-r10.stl","rounded-pill-foot-r4.stl")
(out/"validation/mechanical-fit-r4.json").write_text(json.dumps(report,indent=2)+"\n")
