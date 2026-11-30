"""Fit the common post and precision screw to the existing display and cartridge surfaces (mm)."""
from pathlib import Path
import json, math, runpy, sys
import numpy as np
import trimesh as tm
import manifold3d as m
from shapely.geometry import Point,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
repo,out=[Path(a).resolve() for a in sys.argv[1:]]
root=repo/'hardware/rev-4';dest=out/'mechanical'
p7=root/'battery-cartridge-r7';p10=root/'battery-cartridge-r10';p12=root/'battery-cartridge-r12'
g=runpy.run_path(str(p7/'source/geometry-r7.py'))
arrays=runpy.run_path(str(repo/'hardware/rev-2/print/make-print-v9b.py'))['printable_arrays']
load=g['load']; union=lambda a:m.Manifold.batch_boolean(a,m.OpType.Add)
mounts=g['mounts']
def cyl(x,y,z,top,r,R=None):
    return m.Manifold.cylinder(top-z,r,r if R is None else R,96).translate((x,y,z))
def capsule(x,y,z,top,length,width):
    spine=(length-width)/2
    return m.Manifold.batch_hull([cyl(x+sg*spine,y,z,top,width/2) for sg in [-1,1]])
def save(part,name):
    assert part.status()==m.Error.NoError and len(part.decompose())==1,name
    # Source utility repairs submicron float32 STL rounding T-junctions.
    vertices,faces=arrays(part.simplify(.0001))
    tm.Trimesh(vertices,faces,process=False).export(dest/name)
    persisted=tm.load_mesh(dest/name,process=True)
    assert persisted.is_volume and persisted.is_watertight,name
def screw(x,y,top,length):
    return cyl(x,y,top-length,top-.598,1)+cyl(x,y,top-.6,top-.1,1,1.5)+cyl(x,y,top-.101,top,1.5)
def seat(x,y,top,low):
    # Through clearance, a 90-degree bearing cone and a short cylindrical head rim.
    return cyl(x,y,low,top+.02,1.12)+cyl(x,y,top-.60,top-.10,1.,1.50)+cyl(x,y,top-.101,top+2,1.50)
def post(x,y,z=0,max_body=False):
    r=2.225 if max_body else 2.175
    return (cyl(x,y,z-1.4,z+.001,1.4)+cyl(x,y,z,z+2,r))-cyl(x,y,z-1.5,z+2.1,1.003)
def overlap(a,b):return round(max(0.,(a^b).volume()),5)
def layer(poly,z,top):
    poly=orient(poly,1);s=m.CrossSection([np.array(r.coords)[:-1] for r in [poly.exterior,*poly.interiors]],m.FillRule.NonZero)
    return s.extrude(top-z).translate((0,0,z))
def disk(x,y,r):return Point(x,y).buffer(r,quad_segs=32)
def rounded(x,y,w,h,r):return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=20)
report={}
# Three front locations use one round, one horizontally relieved and one generous socket.
front=root/'battery-cartridge-r4/studies/screen-posts-r1'
cfg=json.loads((front/'source/mount-r1.json').read_text())
outer=rounded(101,70.31,72.33,76.48,1)
rail=outer-rounded(101,70.31,67.33,71.48,.7)-box(88.2,103,113.8,112)
tabs=[];sleeves=[];cuts=[];posts=[];screws=[]
for site,r,slot in zip(cfg['posts'],[2.38,2.38,2.50],[0,.20,0]):
    x,y=site['xy']
    if site['ref']=='H42':x+=.60
    # The extended ear remains below the raw panel and has material around the recess.
    disk_outer=disk(x,y,3.12)
    tabs.append(unary_union([disk_outer,disk(*site['rail'],1.8)]).convex_hull)
    sleeves.append(layer(disk_outer,2.58,4.60))
    def relief(z,h,lo,hi):
        return m.Manifold.batch_hull([cyl(x+off,y,z,h,lo,hi) for off in (-slot,slot)])
    cuts.extend([relief(2.55,2.83,r+.20,r),relief(2.829,3.60,r,r),seat(x,y,4.44,3.59)])
    posts.append(post(x,y,1.60,True));screws.append(screw(x,y,4.44,3))
carrier=layer(unary_union([rail,*tabs]),3.78,4.60)+union(sleeves)
for x,y,w,l in cfg['rest_feet']:carrier+=layer(rounded(x,y,w,l,.28).intersection(outer),1.68,4.6)
carrier-=union(cuts)
save(carrier,'screen-carrier-installed-r3.stl')
save(carrier.mirror((0,1,0)).translate((-101,70.31,0)).rotate((180,0,0)).translate((0,0,4.6)),'screen-carrier-print-r3.stl')
framed=root/'battery-cartridge-r4/source'
frame_clear={}
for name,path in [('flat','swap-frames-r2/cad/LAB-40-flat-mounted-r2.stl'),('wave','sculpted-wave-r5/cad/LAB-40-sculpted-wave-mounted-r5.stl')]:
    frame=load(framed/path).mirror((0,1,0)).translate((101,68.235,0))
    frame_clear[name]=overlap(carrier,frame)
report['carrier']=dict(post_overlap=overlap(carrier,union(posts)),screw_overlap=overlap(carrier,union(screws)),frame_overlap=frame_clear,glass_to_screw_nominal_mm=.31,engagement_mm=2.16)
assert not any([*frame_clear.values(),report['carrier']['post_overlap'],report['carrier']['screw_overlap']]),report['carrier']
# Use the actual placed connector courtyards with package-height envelopes.
placed=json.loads((out/'validation/physical-placement-r3.json').read_text())
def bounded(a,b,c,A,B,C):
    return m.Manifold.cube((A-a,B-b,C-c)).translate((a,b,c))
check={}
for ref,top in [('J3',3.37),('J501',3.60),('J601',3.60)]:
    x,y,X,Y=placed[ref]['bounds'];part=bounded(x,y,1.60,X,Y,top)
    check[ref]=overlap(carrier,part)
for name,x,y,X,Y in [('ribbon neck',97.7,41.235,104.3,71.235),('terminal flare',94.5,71.235,107.5,76.985)]:
    check[name]=overlap(carrier,bounded(x,y,2.65,X,Y,2.95))
assert max(check.values())<.001,check
report['carrier']['under_display_envelope_intersection_mm3']=check
# Build a dimensional 3D body for the KiCad library in native WRL units.
postmesh=post(0,0).to_mesh();pts=postmesh.vert_properties[:,:3]/2.54
(out/'layout/PocketMounts.pretty/SMTWE2020MTJ-r3.wrl').write_text('#VRML V2.0 utf8\nShape { appearance Appearance { material Material { diffuseColor .68 .69 .66 } } geometry IndexedFaceSet { coord Coordinate { point [\n'+''.join('%.6f %.6f %.6f,\n'%tuple(v) for v in pts)+'] } coordIndex [\n'+''.join('%d,%d,%d,-1,\n'%tuple(f) for f in postmesh.tri_verts)+'] } }\n')
report['bases']={};report['lids']={}
packposts=union([post(x,y,0,True) for x,y in mounts]);terminal=load(p7/'mechanical/terminal-board-envelope-r7.stl')
plates={};cells={}
for kind in ('jauch','adafruit328','batteryspace'):
    src=load(p7/'mechanical'/f'{kind}-base-r7.stl')
    pad=src
    for x,y in mounts:
        # Bridge the old 2.5 mm shelf down to the 2.0 mm post while retaining the bed height.
        pad+=cyl(x,y,2.0,2.64,2.42)
        pad-=cyl(x,y,-.04,2.,2.37)+cyl(x,y,1.99,3.5,1.13)
    cells[kind]=load(p7/'mechanical'/f'{kind}-protected-pack-gauge-r7.stl')
    plates[kind]=pad
    save(pad,f'{kind}-contact-base-r3.stl')
    report['bases'][kind]=dict(max_diameter_post_overlap=overlap(pad,packposts),terminal_overlap=overlap(pad,terminal),cell_overlap=overlap(pad,cells[kind]))
    assert max(report['bases'][kind].values())<.001,report['bases'][kind]
foot=load(p10/'mechanical/LAB-40-starter-insert-r10.stl').scale((1,3.0/2.8,1))
save(foot,'rounded-pill-foot-r3.stl')
for size,datum,length in [('standard',11.30,10),('slim',9.55,8)]:
    floor=datum-.482;head=datum-1.10
    fasteners=union([screw(x,y,head,length) for x,y in mounts])
    footprint=union([capsule(x,y,floor,datum+4,6.004,3.20)+cyl(x,y,head-.10,floor+.01,1.60)+seat(x,y,head,2.4) for x,y in mounts])
    installed_feet=union([foot.translate((x,y,floor+.04)) for x,y in mounts])
    for style in ('hills','dunes','triple-reed'):
        path=p12/'mechanical'/f'LAB-40-{size}-triple-reed-shell-r12.stl' if style=='triple-reed' else p10/'mechanical'/f'LAB-40-{size}-{style}-recess-r10.stl'
        orig=load(path);lid=orig-footprint-union([cyl(x,y,1.95,2.655,2.43) for x,y in mounts]);name=f'{size}-{style}-lid-r3'
        save(lid,name+'.stl')
        vals=dict(extent_change_mm=round(float(np.max(np.abs(np.array(lid.bounding_box())-orig.bounding_box()))),5),screw_lid_overlap=overlap(fasteners,lid),foot_lid_overlap=overlap(installed_feet,lid),screw_foot_overlap=overlap(fasteners,installed_feet))
        for kind in (['batteryspace'] if size=='slim' else ['jauch','adafruit328']):
            vals[kind+'_lid_to_base']=overlap(lid,plates[kind]);vals[kind+'_screw_to_cell']=overlap(fasteners,cells[kind]);vals[kind+'_screw_to_base']=overlap(fasteners,plates[kind])
        assert max(vals.values())<.004,(name,vals)
        vals.update(screw_length_mm=length,thread_engagement_mm=round(2-(head-length),2),nominal_screw_tip_above_rear_PCB_mm=round(head-length,2))
        report['lids'][name]=vals
        print(name,vals,flush=True)
(out/'validation/mechanical-fit-r3.json').write_text(json.dumps(report,indent=2)+'\n')
