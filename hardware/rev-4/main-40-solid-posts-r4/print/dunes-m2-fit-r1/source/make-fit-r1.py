"""Generate the four-M2 mechanical tester in the standard R4 cartridge coordinate system (mm)."""
from pathlib import Path
import json,math,runpy,sys
import manifold3d as m
import numpy as np
import trimesh as tm

repo,out,work=(Path(p).resolve() for p in sys.argv[1:])
root=repo/"hardware/rev-4"
r4=root/"main-40-solid-posts-r4"
r7=root/"battery-cartridge-r7"
g=runpy.run_path(str(r7/"source/geometry-r7.py"))
load=g["load"]
repair=runpy.run_path(str(repo/"hardware/rev-2/print/make-print-v9b.py"))["printable_arrays"]
M=m.Manifold
def tube(x,y,z,Z,r,R=None):
    return M.cylinder(Z-z,r,r if R is None else R,80).translate((x,y,z))
def box(x,y,w,l,z,Z):
    return M.cube([w,l,Z-z]).translate((x-w/2,y-l/2,z))
def capsule(x,y,w,h,z,Z):
    return M.batch_hull([tube(x+sg*(w-h)/2,y,z,Z,h/2) for sg in (-1,1)])
def hexagon(x,y,z,Z,af,angle):
    return M.cylinder(Z-z,af/math.sqrt(3),af/math.sqrt(3),6).rotate((0,0,angle)).translate((x,y,z))
def socket(x,y,z,Z,af,angle,direction,travel):
    hexcut=hexagon(x,y,z,Z,af,angle)
    return M.batch_hull([hexcut,hexcut.translate((direction[0]*travel,direction[1]*travel,0))])
def postshape(x,y,z,Z,r,outer_flat):
    # Flat on the short-edge side preserves the narrow strip of tray at each end.
    a=tube(x,y,z,Z,r)
    away=1 if y>0 else -1
    return a-box(x,y+away*(outer_flat+5),16,10,z-.05,Z+.05)
def vol(a,b):
    return round(max(0.,(a^b).volume()),5)
def screw(x,y,face,r,length,down):
    run=r-1.0
    if down:
        return tube(x,y,face-length,face-run+.0001,1.0)+tube(x,y,face-run,face,1.0,r)
    return tube(x,y,face,face+run,r,1.0)+tube(x,y,face+run-.0001,face+length,1.0)
def save(part,name,lift=0):
    assert part.status()==m.Error.NoError and len(part.decompose())==1,(name,part.status(),len(part.decompose()))
    mesh=part.translate((0,0,lift))
    vertices,faces=repair(mesh.simplify(.0008))
    dst=out/("LAB-40-"+name+"-M2fit-r1.stl")
    tm.Trimesh(vertices,faces,process=False).export(dst)
    back=load(dst)
    assert len(back.decompose())==1 and abs(back.bounding_box()[2])<.001,(name,back.bounding_box())
    return dst
mounts=g["mounts"]
closures=g["closures"](False)
oldrear=load(r4/"print/two-piece-dummy-r1/LAB-40-R4-rear-dummy-r1.stl")
# Move the rear board into pack coordinates. Its outer PCB surface is now z=0.
rear=oldrear.translate((-40,-69,-.8))
base=load(r4/"mechanical/adafruit328-contact-base-r4.stl")
lid=load(r4/"mechanical/standard-dunes-lid-r4.stl")
cell=load(r7/"mechanical/adafruit328-protected-pack-gauge-r7.stl")
floor=10.82
seat_r=2.30
seat_z=10.34
for x,y in mounts:
    # Add a bushing and fill the original narrow pilot before cutting the side pocket.
    rear+=postshape(x,y,-.035,5.90,3.25,2.84)
    rear-=socket(x,y,3.00,4.92,4.36,0,(1,0),5.0)+tube(x,y,1.38,6.05,1.18)
    # Matching pack sleeve accepts the taller posts and bears on the tray rim.
    shellpillar=postshape(x,y,2.65,10.27,3.82,3.10)
    lid+=shellpillar
    counter=postshape(x,y,-.20,6.08,3.53,3.12)
    lid-=counter+tube(x,y,5.9,13.5,1.19)
    lid-=tube(x,y,seat_z-(seat_r-1.0),seat_z,1.0,seat_r)+tube(x,y,seat_z-.001,14.4,seat_r)
    lid-=capsule(x,y,6.85,5.0,floor,14.5)
    collar=postshape(x,y,.05,2.65,3.96,3.39)
    base+=collar
    base-=counter
for x,y in closures:
    # The closure screw enters from the board-facing side. Bury the head inside the tray.
    base+=tube(x,y,.05,2.55,2.66)
    base-=tube(x,y,-.22,.20,seat_r)+tube(x,y,.20,.20+(seat_r-1.0),seat_r,1.0)+tube(x,y,.20,2.65,1.18)
    # Fill the previous pocket. A new side entry and deeper blind bore accept the 8 mm screw.
    lid+=tube(x,y,2.55,9.65,3.18)
    inward=-1 if y>0 else 1
    lid-=socket(x,y,4.12,6.04,4.36,30,(0,inward),6.10)+tube(x,y,2.50,9.37,1.18)
# Preserve the lower shell exterior wherever the enlarged internal sleeve approaches its lip.
# The upright shell and tray share a z=2.65 screw pad, with the original hard mating faces.
base-=lid
# Reuse the existing rounded starter insert profile in the enlarged hardware pocket.
endcap=M.sphere(1,96).scale((2.34,2.34,.76))
foot=M.batch_hull([endcap.translate((v,0,.28)) for v in (-.93,.93)]) ^ box(0,0,8,6,0,2)
items=[
 ("Rear - M2 mounting posts",save(rear.translate((40,69,.8)),"board-rear"),53,128),
 ("Dunes lid",save(lid,"Dunes-lid",-lid.bounding_box()[2]),141,185),
 ("Standard pack tray",save(base,"pack-tray",-base.bounding_box()[2]),141,72),
 ("2500 mAh dummy",save(cell,"cell-dummy",-cell.bounding_box()[2]),214,130),
 ("Upper pill foot",save(foot,"pill-foot",-foot.bounding_box()[2]),208,78)]
items.append(("Lower pill foot",items[-1][1],220,78))
# Assemble in nominal coordinates and check the insertion path and fasteners at both tolerance limits.
result={"mount_centers_mm":mounts,"tray_screw_centers_mm":closures,"captured_nut_socket_AF_mm":4.36,"slot_height_mm":1.92,
        "hardware_gauge":{"screw_total_length_mm":[7.85,8.15],"head_diameter_mm":[3.70,4.60],"head_angle_deg":90,"nut_AF_mm":4.00,"nut_height_mm":1.60}}
fits={"tray_on_host":vol(base,rear),"lid_on_host":vol(lid,rear),"closed_lid_on_tray":vol(lid,base),"cell_to_lid":vol(cell,lid),"cell_to_tray":vol(cell,base)}
for x,y in mounts:
    fits[f"pill_on_lid_{y}"]=vol(foot.translate((x,y,floor+.02)),lid)
for tag,locations,down in (("mount",mounts,True),("closure",closures,False)):
    for x,y in locations:
        entry=(1,0) if down else (0,-1 if y>0 else 1)
        angle=0 if down else 30
        nutlow=4.92-1.60 if down else 4.12
        nut=hexagon(x,y,nutlow,nutlow+1.60,4.,angle)-tube(x,y,nutlow-.1,nutlow+1.70,1.01)
        holder=rear if down else lid
        # Check the entire straight nut insertion sweep, not just its seated position.
        sweep=M.batch_hull([hexagon(x,y,nutlow,nutlow+1.60,4.,angle).translate((entry[0]*d,entry[1]*d,0)) for d in (0,5.2)])
        fits[f"{tag}_{y}_nut_entry"]=vol(holder,sweep)
        for head_d,length in ((3.70,7.85),(3.70,8.15),(4.60,7.85),(4.60,8.15)):
            rad=head_d/2
            face=seat_z-(seat_r-rad) if down else .20+(seat_r-rad)
            fast=screw(x,y,face,rad,length,down)
            key=f"{tag}_{y}_{head_d}_{length}"
            fits[key]=max(vol(fast,part) for part in (base,lid,rear,cell,nut))
            tip=face-length if down else face+length
            margin=tip-1.38 if down else 9.37-tip
            through=nutlow-tip if down else tip-(nutlow+1.6)
            assert margin>.30 and through>.4,(key,margin,through)
for dz in (.1,.5,1.,2.0,4.,6.,14.):
    fits[f"pack_approach_{dz}"]=max(vol(rear,part.translate((0,0,dz))) for part in (base,lid))
result["CAD_intersections_mm3"]=fits
result["max_overlap_mm3"]=max(fits.values())
result["head_face_to_board_min_mm"]=.20
result["nominal_post_top_clearance_mm"]=.18
(work/"fit.json").write_text(json.dumps(result,indent=2)+"\n")
print("largest intersections:",sorted(fits.items(),key=lambda x:x[1],reverse=True)[:8],flush=True)
assert max(fits.values())<.003,[(n,v) for n,v in fits.items() if v>=.003]
(work/"items.json").write_text(json.dumps([dict(name=n,file=f.name,x=x,y=y) for n,f,x,y in items],indent=2))
