"""Assemble the two seam-down printable faces. Geometry is in mm."""
from pathlib import Path
import json, re, runpy, sys
import numpy as np
import manifold3d as m
import trimesh as tm

repo,work,out=(Path(a).resolve() for a in sys.argv[1:])
host=repo/"hardware/rev-4/main-40-solid-posts-r4"
base=runpy.run_path(str(repo/"hardware/rev-a/print/make_model.py"))
old=runpy.run_path(str(repo/"hardware/rev-2/print/make-print-v9b.py"))
pad,rounded,cyl,union=[base[n] for n in ("pad","rounded","cylinder","union")]
layout=next((host/"layout").glob("*.kicad_pcb")).read_text()
parts=json.loads((work/"geom.json").read_text())
W,L=80,163.765
def xy(ref):
    x,y=parts[ref]["xy"];return x-61,192-y
rings=json.loads((work/"outline.json").read_text())
area=m.CrossSection(rings,m.FillRule.EvenOdd)
clip=area.extrude(12).translate((0,0,-.002))
def relief(side):
    h=np.load(work/(side+".npy")).round(3)
    # The KiCad render tessellates solder mask and copper separately. A smooth 0.80 mm
    # half-board gives the cartridge its PCB datum and avoids sub-layer silk artifacts.
    h[h<.92]=.8
    return old["height_solid"](h).scale((1,L/163.8,1)) ^ clip
front=relief("front");rear=relief("rear")
digits=("abcdef","bc","abdeg","abcdg","bcfg","acdfg","acdefg","abc","abcdefg","abcdfg")
segments=dict(a=(0,.78,1.02,.4),b=(.34,.4,.4,.83),c=(.34,-.4,.4,.83),
              d=(0,-.78,1.02,.4),e=(-.34,-.4,.4,.83),f=(-.34,.4,.4,.83),g=(0,0,1.02,.4))
labels=re.findall(r'\(gr_text "(\d{2})"\s+\(at ([\d.]+) ([\d.]+) 0\)\s+\(layer "F.SilkS"\)',layout)
assert sorted(row[0] for row in labels)==[f"{i:02}" for i in range(1,21)]
marks=[]
for label,x,y in labels:
    for digit,offset in zip(label,(-.68,.68)):
        for seg in digits[int(digit)]:
            dx,dy,width,height=segments[seg]
            marks.append(pad(float(x)-61+offset+dx,192-float(y)+dy,width,height,.07,.78,1.14))
front+=union(marks)

# Glass and housing use the Adafruit #5795 rigid body and its off-center 71.93 mm active area.
cx,cy=40,192-70.31
def solid_from_stl(path):
    mesh=tm.load_mesh(path,process=True)
    return m.Manifold(m.Mesh(np.float32(mesh.vertices),np.uint32(mesh.faces)))
carrier=solid_from_stl(host/"mechanical/screen-carrier-installed-r4.stl").mirror((0,1,0)).translate((-61,192,-.8))
# A hidden drafted backing bridges the native rail and the glass edge one layer at a time.
support=m.Manifold.batch_hull([pad(cx,cy,70.20,74.50,.60,.72,.82),
                               pad(cx,cy,74.55,78.70,.58,3.93,3.98)])
metal=pad(cx,cy,74.63,78.78,.58,3.95,4.768)
glass=pad(cx,cy,74.83,78.98,.60,4.68,5.41)
active=rounded(cx,cy+2.075,71.93,71.93,.28)
border=(active-active.offset(-.48)).extrude(.36).translate((0,0,5.15))
front+=carrier+support+metal+(glass-border)

# The KiCad switch fabrication layer separates the 9 x 3.6 body and its 1.5 mm tab.
sx,sy=xy("SW21")
switch=pad(sx,sy,9,3.6,.16,.77,2.34)
switch+=pad(sx+1.25,sy+2.65,1.5,2.30,.13,1.33,2.29)
rear+=switch
# A shallow mouth at each socket retains the connector side of the fit model.
jx,jy=xy("J1")
cuts=[pad(jx,.65,7.30,2.50,.30,1.59,3.34)]
ax,ay=xy("J5")
cuts.append(cyl(0,0,0,4.0,1.64).rotate((0,90,0)).translate((ax-2.55,ay,2.95)))
dx,dy=xy("J4")
cuts.append(pad(dx,dy-.40,24.25,3.20,.24,1.16,2.49))
for ref in ("J801","J802"):
    xx,yy=xy(ref)
    outside=xx+1.87 if xx>40 else xx-1.87
    cuts.append(pad(outside,yy,2.15,10.12,.18,1.43,3.03))
# Boss pilots remain blind. These are plain PLA fit features and carry no thread rating.
for ref in ("H901","H902"):
    x,y=xy(ref)
    rear+=cyl(x,y,.77,2.53,1.65)
    cuts.append(cyl(x,y,1.80,1.56,.72))
# Fixed contact replicas end at the mated land height so a rigid dummy pack can sit down.
for ref in ("J901","J902","J903","J904","J915","J916"):
    x,y=xy(ref)
    rear+=pad(x,y,1.50,2.75,.24,.77,1.10)+pad(x,y,1.18,1.82,.45,1.065,2.30)
rear-=union(cuts)
# A left/right reflection gives the rear its own seam-down print orientation.
rear=rear.mirror((1,0,0)).translate((W,0,0))
assert abs((front ^ rear.mirror((1,0,0)).translate((W,0,0)).mirror((0,0,1))).volume())<.001

report={"board_outline_mm":[W,L,1.6],"glass_mm":[74.83,78.98,1.46],"assembled_panel_face_above_front_pcb_mm":4.61,
        "rear_post_spacing_mm":round(np.linalg.norm(np.subtract(xy("H901"),xy("H902"))),3),"key_legends":len(labels),
        "contact_count":6,"seam":"Two flat glue faces at PCB midplane","meshes":{}}
items=[("Front - screen and keypad",front,40,45),("Rear - camera and mounts",rear,135,45)]
for (name,part,_,_),side in zip(items,("front","rear")):
    assert part.status()==m.Error.NoError and len(part.decompose())==1
    vertices,faces=old["printable_arrays"](part)
    mesh=tm.Trimesh(vertices,faces,process=False)
    file=out/f"LAB-40-R4-{side}-dummy-r1.stl"
    mesh.export(file)
    reread=tm.load_mesh(file,process=True)
    assert reread.is_watertight and reread.is_volume and reread.is_winding_consistent
    assert len(solid_from_stl(file).decompose())==1 and abs(reread.bounds[0,2])<.001
    report["meshes"][side]={"bounds_mm":reread.bounds.round(3).tolist(),"facets":len(faces),"connected_watertight_solids":1}
    print(side,report["meshes"][side],flush=True)
base["plate_3mf"].__globals__["arrays"]=old["printable_arrays"]
base["plate_3mf"](items,work/"layout.3mf")
(work/"geometry.json").write_text(json.dumps(report,indent=2)+"\n")
