"""Build print meshes from the R6 exterior. Dimensions in mm, host rear face Z=0.
Usage: python geometry-r7.py /path/to/jauch-lower-seam-r6 /path/to/output
Dependencies: manifold3d, trimesh, numpy.
"""
import json, sys
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh

M = m.Manifold
mounts = [(0,44.2), (0,-45.4)]
contacts = [(-8,'SDA'),(-4.8,'PACK_POS'),(-1.6,'PACK_TS'),(1.6,'GND'),(4.8,'PACK_RATE'),(8,'SCL')]
# style, protected package W,L,H, center Y, supporting floor Z, crown drop
cells = {'jauch':(59.5,78.5,7.9,2.,1.01,2.), 'adafruit328':(50.5,62.5,8.1,4.,1.01,2.),
         'batteryspace':(51.,87.,4.5,-.60,2.85,3.75)}
def block(x,y,w,l,z,h):
    return M.cube((w,l,h)).translate((x-w/2,y-l/2,z))
def cyl(x,y,z,h,r,r2=None):
    return M.cylinder(h,r,r if r2 is None else r2,64).translate((x,y,z))
def rr(x,y,w,l,z,h,r):
    return m.CrossSection.square((w-2*r,l-2*r),center=True).offset(r,m.JoinType.Round,circular_segments=40).extrude(h).translate((x,y,z))
def load(path):
    t=trimesh.load_mesh(path); assert t.is_volume, path
    s=M(m.Mesh(np.asarray(t.vertices,np.float32),np.asarray(t.faces,np.uint32)))
    assert s.status()==m.Error.NoError
    return s
def write(s,path,single=True):
    assert s.status()==m.Error.NoError and (not single or len(s.decompose())==1),path
    g=s.to_mesh(); t=trimesh.Trimesh(g.vert_properties[:,:3],g.tri_verts,process=True)
    t.merge_vertices(digits_vertex=5)
    t.update_faces(t.nondegenerate_faces(height=1e-10));t.update_faces(t.unique_faces());t.remove_unreferenced_vertices()
    t.export(path); k=load(path)
    assert not single or len(k.decompose())==1,path
def closures(slim):
    return [(-28.35,37.5),(28.35,-33.0)] if slim else [(-21,44.4),(22,-44.4)]
def cellbody(kind):
    w,l,t,y,z,_=cells[kind]
    return rr(0,y,w,l,z+.20,t,.55)
def terminal():
    strip=block(0,-40.08,59.2,5.2,1.50,.60)
    for side in (-1,1):
        strip+=block(side*27.05,-43.95,5.10,6.1,1.50,.60)
    return strip
def make_plate(old,kind):
    w,l,t,y,bed,drop=cells[kind]; slim=kind=='batteryspace'
    rim=old ^ block(0,0,80,110,.05,1.60)
    rim-=rr(0,0,60.7,95,.99,1.5,2.4)
    plate=rim+rr(0,0,61.5,95.7,.05,.96,2.8)
    # Fill the superseded R6 terminal opening and closure holes in the low skin.
    plate+=rr(0,-39.7,22,6,.05,.96,.9)
    for x,yc in [(-21,44.4),(22,-44.4)]:
        plate+=cyl(x,yc,.05,.96,2.25)
    if slim:
        # Broad adhesive rails raise the thin pack above the terminal and post counterbores.
        for x in (-17,0,17):
            plate+=rr(x,y,8,75,1.0,bed-1.0,2)
    # Six independent spring openings. The PCB is seated on hard stops at z=1.50.
    seat=block(0,-40.1,59.8,5.6,.98,.52)
    for side in (-1,1): seat+=block(side*27.05,-43.9,5.65,6.8,.98,.52)
    plate+=seat
    for x,signal in contacts:
        plate-=rr(x,-39.7,2.78,4.12,-.1,1.65,.28)
    # Card slides under four supported lips. Positive retention takes spring load
    # even with the lid off. Lock against withdrawal at the two outer ears.
    for x in (-14,-6,6,14):
        plate+=block(x,-43.28,3.6,.9,.97,1.81)
        plate+=block(x,-42.58,3.6,1.5,2.22,.56)
    # Hard supports around the host posts, screws and bounded clearances.
    for x,yy in mounts:
        plate+=cyl(x,yy,.05,2.65-.05,2.78)
        plate-=cyl(x,yy,-.1,2.60,2.15)
        plate-=cyl(x,yy,2.48,1.0,.99)
    for x,yy in closures(slim):
        plate+=cyl(x,yy,.05,2.55-.05,2.57)
        plate-=cyl(x,yy,-.15,.20,2.02)
        plate-=cyl(x,yy,.049,.93,2.02,1.09)
        plate-=cyl(x,yy,.975,3,1.09)
    # Two shallow end guides and four side guides locate the adhesive placement.
    for sg in (-1,1):
        for xx in (() if sg<0 and kind=="jauch" else (-12,12)):
            yy=y+sg*(l/2+.68)
            plate+=rr(xx,yy,4,.8,.99,bed+.8-.99,.25)
        for yy in ((y+15,) if slim and sg<0 else (y-15,y+15)):
            xx=sg*(w/2+.64)
            plate+=rr(xx,yy,.74,5,.99,bed+.8-.99,.23)
    # Remove seat material inside the card clearance including in the long-cell rails.
    relief=block(0,-40.08,59.45,5.45,1.50,0.68)
    for side in (-1,1): relief+=block(side*27.05,-43.95,5.35,6.35,1.50,.68)
    plate-=relief
    # Leave a vertical entry at +1.15 mm and clear the path back beneath the lips.
    entry=relief.translate((0,1.15,0))
    plate-=entry.minkowski_sum(block(0,0,.005,.005,0,3.0))
    plate-=m.Manifold.batch_hull([relief ^ block(0,-40,61,6,1.5,.68),
                                 entry ^ block(0,-39,61,6,1.5,.68)])
    # A thin adhesive bond at each ear prevents the populated card sliding back out.
    for s in (-1,1):
        plate-=block(s*27.05,-45.10,3.2,3.0,1.32,.20)
    if kind=='jauch':
        plate-=rr(0,y,w+.36,l+.36,1.01,2,.5)
    plate=plate ^ (block(0,0,85,110,-.1,1.75)+rr(0,0,60.4,95,1.64,5,2.35))
    return plate
def make_shell(original,kind):
    w,l,t,y,bed,d=cells[kind]; slim=kind=='batteryspace'
    def move(points):
        p=points.copy()
        # Keep both shaped ends rigid. Shorten the near-vertical middle wall band only.
        p[:,2]-=d*np.clip((p[:,2]-6.45)/4.45,0,1)
        return p
    body=original.warp_batch(move)
    roof=12.1-d
    # Clear the old lid-dependent clamps and internal towers. The cutter stays
    # inside the upright perimeter walls and below the underside of the roof.
    body-=rr(0,0,60.15,94.9,1.64,roof-1.64+.01,1.3)
    for x,yy in mounts:
        s=np.sign(yy)
        tower=cyl(x,yy,2.65,roof+.20-2.65,2.56)
        if slim:
            # Toward the cell the mid-height tower opens, leaving a horseshoe load path.
            tower-=block(x, yy-s*2.8,6,5.6,2.63,5.30)
        tower-=cyl(x,yy,2.55,roof+.6,.99)
        body+=tower
    for x,yy in closures(slim):
        tower=cyl(x,yy,2.55,roof+.19-2.55,2.58)
        # Stay inside the original outline at both short ends.
        body+=tower
        body-=cyl(x,yy,2.54,4.3,1.10)
        nut=M.cylinder(1.78,4.18/np.sqrt(3),4.18/np.sqrt(3),6).rotate((0,0,30)).translate((x,yy,4.10))
        inward=-np.sign(yy)
        body-=nut+block(x,yy+inward*2.1,4.18,4.25,4.10,1.78)
    if slim:
        # Pocket the inward sector of the closure bosses where the long pouch passes.
        # M2 nut and bore must stay outside this clearance envelope.
        body-=rr(0,y,w+.5,l+.47,bed+.05,t+.43,.55)
    return body
def zhits(s,x,y):
    return [h.position[2] for h in s.ray_cast((x,y,-1),(x,y,20))]
def make(root,out):
    meshes=out/'mechanical'; meshes.mkdir(exist_ok=True)
    origplate=load(root/'LAB-40-Jauch-common-bottom-plate-r6.stl')
    orig={s:load(root/f'LAB-40-Jauch-{s}-shell-r6.stl') for s in ('hills','dunes')}
    report={}
    for kind,(w,l,t,y,bed,shift) in cells.items():
        slim=kind=='batteryspace'; board=terminal(); cell=cellbody(kind)
        plate=make_plate(origplate,kind)
        write(plate,meshes/f'{kind}-base-r7.stl')
        write(cell,meshes/f'{kind}-protected-pack-gauge-r7.stl')
        write(board,meshes/'terminal-board-envelope-r7.stl')
        sensor=block(0,y,4,14,bed+.2+t,.5)
        for style in orig:
            shell=make_shell(orig[style],kind)
            if kind!='adafruit328': write(shell,meshes/f'{"slim" if slim else "standard"}-{style}-shell-r7.stl')
            removal=[abs((shell.translate((0,0,z)) ^ (plate+cell+board+sensor)).volume()) for z in (0,.15,.5,1,2,4,8,16)]
            overlaps={k:round(abs((a^b).volume()),6) for k,a,b in [('pouch_base',cell,plate),('pcb_base',board,plate),('pcb_pouch',board,cell),('pouch_shell',cell,shell),('shell_base',plate,shell)]}
            err=max(abs(zhits(shell,x,yy)[-1]+shift-zhits(orig[style],x,yy)[-1]) for x in np.linspace(-28,28,13) for yy in np.linspace(-43,43,23) if not(abs(x)<2 and abs(yy)>42))
            smin=min(zhits(shell,x,yy)[0] for x in (-1.8,0,1.8) for yy in (y-6,y,y+6))-(bed+.2+t+.5)
            install=max(abs((board.translate((0,dy,0))^plate).volume()) for dy in np.linspace(0,1.15,15))
            report[kind+'-'+style]=dict(maximum_overlap_mm3=overlaps,max_opening_intersection_mm3=round(max(removal),6),card_slide_intersection_mm3=round(install,6),crown_sample_max_rigid_translation_error_mm=round(err,6),depth_mm=round(shell.bounding_box()[5]-.05,3),seat_floor_mm=round(bed-.05,2),sensor_clearance_mm=round(smin,3),external_seam_mm=1.60)
            print(kind,style,report[kind+'-'+style],flush=True)
    (out/'validation'/'mechanical-fit-r7.json').write_text(json.dumps(report,indent=2)+'\n')
    for v in report.values():
        assert max(v['maximum_overlap_mm3'].values())<.005 and v['max_opening_intersection_mm3']<.005 and v['card_slide_intersection_mm3']<.005,v
        assert v['crown_sample_max_rigid_translation_error_mm']<.008 and v['sensor_clearance_mm']>.1,v
if __name__=='__main__': make(*[Path(a).resolve() for a in sys.argv[1:]])
