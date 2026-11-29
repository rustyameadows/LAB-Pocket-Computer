"""Generate the tray in board coordinates, the physical fit pair and review hardware.
Usage: python build-r1.py REPO OUT
"""
from pathlib import Path
import json, sys, runpy
import manifold3d as m
import numpy as np
import trimesh as tm
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

repo, out = [Path(v).resolve() for v in sys.argv[1:]]
out.mkdir(parents=True, exist_ok=True)
pack = repo/'hardware/rev-4/battery-cartridge-r4'
cfg = json.loads(Path(__file__).with_name('mount-r1.json').read_text())
arrays = runpy.run_path(str(repo/'hardware/rev-2/print/make-print-v9b.py'))['printable_arrays']
def rect(x,y,w,h,r):
    return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=16)
def disk(x,y,r):
    return Point(x,y).buffer(r,quad_segs=24)
def layer(p,low,high):
    p=orient(p,1)
    contours = [np.asarray(ring.coords)[:-1] for ring in (p.exterior,*p.interiors)]
    return m.CrossSection(contours,m.FillRule.NonZero).extrude(high-low).translate((0,0,low))
def cylinder(x,y,low,high,r1,r2=None):
    return m.Manifold.cylinder(high-low,r1,r1 if r2 is None else r2,96).translate((x,y,low))
def socket(x,y,low,high,lo,hi,half):
    ends=[cylinder(x+off,y,low,high,lo,hi) for off in (-half,half)]
    return m.Manifold.batch_hull(ends) if half else ends[0]
def union(parts):
    return m.Manifold.batch_boolean(parts,m.OpType.Add)
def mesh(path):
    t=tm.load_mesh(path,process=True)
    return m.Manifold(m.Mesh(np.float32(t.vertices),np.uint32(t.faces)))
def save(name,solid,single=True):
    assert solid.status()==m.Error.NoError and not solid.is_empty(), name
    if single:
        assert len(solid.decompose())==1, name
    points,faces=arrays(solid)
    t=tm.Trimesh(points,faces,process=False)
    assert t.is_volume and t.is_watertight and t.is_winding_consistent, name
    path=out/(name+'.stl')
    t.export(path)
    print(name,t.bounds.round(3).tolist(),len(t.faces),flush=True)
    return t

post_top=cfg['post_top']
face=cfg['carrier_top']
outer=rect(101,70.31,72.33,76.48,1.0)
rail=outer-rect(101,70.31,67.33,71.48,.70)-box(88.2,103,113.8,112)
tabs=[]
sleeves=[]
cuts=[]
for site in cfg['posts']:
    x,y=site['xy']
    bridge=unary_union([disk(x,y,2.85),disk(*site['rail'],1.80)]).convex_hull
    tabs.append(bridge.intersection(outer))
    sleeves.append(layer(disk(x,y,2.85).intersection(outer),2.58,face))
    r,half=site['recess_radius'],site['slot_half']
    cuts.extend([socket(x,y,2.57,2.85,r+.28,r,half),
                 socket(x,y,2.849,post_top,r,r,half),
                 cylinder(x,y,3.59,4.62,1.025),
                 cylinder(x,y,3.885,4.65,1.025,1.79)])
tray=layer(unary_union([rail,*tabs]),3.78,face)+union(sleeves)
for x,y,w,h in cfg['rest_feet']:
    # The relief lets the three metal seats define the installed plane.
    tray+=layer(rect(x,y,w,h,.28).intersection(outer),1.68,face)
tray-=union(cuts)
save('LAB-40-carrier-native-r1',tray)
# Native PCB Y points down. Convert to a physical right-handed assembly FIRST.
front_oriented=tray.mirror((0,1,0)).translate((-101,70.31,0))
to_bed=front_oriented.rotate((180,0,0)).translate((0,0,face))
save('LAB-40-screen-carrier-print-r1',to_bed)
# Same split and register holes as the previous front. Printed pilot bosses
# imitate the commercial steel spacers for trial assembly with the existing rear.
front=mesh(pack/'print/modular-fit-r1/LAB-40-pcb-front-kit-r1.stl')
posts=[]; screws=[]; lands=[]
for site in cfg['posts']:
    x,y=site['xy']
    fx,fy=x-61,192-y
    front+=cylinder(fx,fy,.65,2.8,1.65)
    front-=cylinder(fx,fy,.22,2.85,.66)
    post=cylinder(x,y,.90,1.61,.95)+cylinder(x,y,1.60,post_top,1.65)
    post-=cylinder(x,y,.89,3.61,.68)
    posts.append(post)
    lands.append(cylinder(x,y,1.58,1.635,2)-cylinder(x,y,1.57,1.65,1.05))
    # Envelope screw. The thread pitch and minor detail are omitted in the visual.
    cap=cfg['screw_top']
    screw=union([cylinder(x,y,cap-3,cap-.77,.80),
                 cylinder(x,y,cap-.78,cap-.08,.80,1.50),
                 cylinder(x,y,cap-.08,cap,1.50)])
    for angle in [0,90]:
        drive=m.Manifold.cube((1.73,.32,.46),True).rotate((0,0,angle))
        screw-=drive.translate((x,y,cap-.16))
    screws.append(screw)
save('LAB-40-pcb-front-posts-print-r1',front)
# Turn the delivered STL over and place it on the revised split-board sample.
installed_print=to_bed.rotate((180,0,0)).translate((40,192-70.31,face-.8))
fit_overlap=(installed_print ^ front).volume()
print('Printed front vs reseated, flipped carrier mm3',fit_overlap,flush=True)
assert fit_overlap<1e-4,fit_overlap
save('LAB-40-steel-posts-native-r1',union(posts),False)
save('LAB-40-flush-screws-native-r1',union(screws),False)
save('LAB-40-solder-lands-native-r1',union(lands),False)
assert (tray ^ union(posts)).volume()<1e-5
assert (tray ^ union(screws)).volume()<1e-5
prior=mesh(pack/'source/hidden-mount-study-r1/cradle-study-r1.stl')
frame=mesh(pack/'source/sculpted-wave-r5/cad/LAB-40-sculpted-wave-mounted-r5.stl')
# Accessory source has x = native X - 101, y = 68.235 - native Y.
accessory_native=frame.mirror((0,1,0)).translate((101,68.235,0))
overlap=(tray ^ accessory_native).volume()
assert overlap<1e-5,overlap
flat=mesh(pack/'source/swap-frames-r2/cad/LAB-40-flat-mounted-r2.stl')
flat_native=flat.mirror((0,1,0)).translate((101,68.235,0))
assert (flat_native ^ tray).volume()<1e-5
print('Frame overlap mm3',round(overlap,7),'Original tray bbox',prior.bounding_box(),flush=True)
