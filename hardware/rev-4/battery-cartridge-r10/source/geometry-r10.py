"""Cut two small, vertical-wall pill pockets into the original R7 shells."""
from pathlib import Path
import hashlib, json, math, runpy, sys
import numpy as np
import manifold3d as md

INSERT_LENGTH = 5.8
INSERT_WIDTH = 2.8
PER_SIDE = .10
DEPTH = .48
SKIRT_HEIGHT = .28
DOME_RISE = .76
INSERT_HEIGHT = SKIRT_HEIGHT + DOME_RISE
BOND_ALLOWANCE = .04
MOUNT_SETDOWN = 1.00

def build(r7,r8,out):
    base = runpy.run_path(str(r7/'source/geometry-r7.py'))
    old = runpy.run_path(str(r8/'source/geometry-r8.py'))
    capsule = old['stadium']
    cyl = base['cyl']
    spine=(INSERT_LENGTH-INSERT_WIDTH)/2
    radius=INSERT_WIDTH/2
    dest=out/'mechanical'
    # A compressed spherical end at each end of the spine makes a continuous rounded crown.
    # Trim the lower portion flat for bonding and bed contact. The widest ring seats in the recess.
    endcap=md.Manifold.sphere(1,128).scale((radius,radius,DOME_RISE))
    dome=md.Manifold.batch_hull([endcap.translate((x,0,SKIRT_HEIGHT)) for x in (-spine,spine)])
    insert=dome ^ base['block'](0,0,9,5,0,2)
    np.testing.assert_allclose(insert.bounding_box(),(-2.9,-1.4,0,2.9,1.4,INSERT_HEIGHT),atol=.001)
    foot=dest/'LAB-40-starter-insert-r10.stl'
    base['write'](insert,foot)
    insert=base['load'](foot)
    results={}
    for size,datum in old['SEAT'].items():
        floor=datum-DEPTH
        screw_z=datum-MOUNT_SETDOWN
        screw_length=9 if size=='standard' else 7
        # All solid operations on the old shell are cuts. Axes come directly from the R7 mount pattern.
        well=capsule(spine,[(floor,radius+PER_SIDE),(datum+4,radius+PER_SIDE)])
        # Preserve the original shank bore. Cut the conical seat with its 90 degree bearing surface.
        # The head is below the recess floor. A straight driver-access bore joins it to the floor.
        cone=cyl(0,0,screw_z-.51,.51,.99,1.50)
        relief=cyl(0,0,screw_z,floor-screw_z+.01,1.50)
        one_cut=well+cone+relief
        for style in ('hills','dunes'):
            src=r7/'mechanical'/f'{size}-{style}-shell-r7.stl'
            shell0=base['load'](src)
            cut=md.Manifold.batch_boolean([one_cut.translate((0,y,0)) for x,y in base['mounts']],md.OpType.Add)
            p=dest/f'LAB-40-{size}-{style}-recess-r10.stl'
            old['write_shell'](shell0-cut,p)
            shell=base['load'](p)
            assert len(shell.decompose())==1
            added=abs((shell-shell0).volume())
            removed=abs(((shell0-shell)-cut).volume())
            envelope=np.max(np.abs(np.array(shell.bounding_box())-shell0.bounding_box()))
            assert added<.0001 and removed<.001 and envelope<.0001,(added,removed,envelope)
            min_skin=10.;local_peaks=[];interference=0.;min_bond_area=100.
            for x,y in base['mounts']:
                installed=insert.translate((0,y,floor+BOND_ALLOWANCE))
                interference=max(interference,abs((installed^shell).volume()))
                bearing=installed.slice(floor+BOND_ALLOWANCE+.001)^shell.slice(floor-.005)
                min_bond_area=min(min_bond_area,bearing.area())
                # A measured 2.90 mm head has 0.05 mm nominal clearance on each side at entry.
                gauge=cyl(0,y,screw_z,datum+1-screw_z,1.45)
                assert abs((gauge^shell).volume())<.0001
                head=cyl(0,y,screw_z-.70,.70,.8,1.50)
                shaft=cyl(0,y,screw_z-screw_length,screw_length-.70,.8)
                assert abs(((head+shaft)^shell).volume())<.001
                assert not base['zhits'](shell,0,y)
                # Check full circumferential bearing on the lowered screw seat, including the slim screw boss.
                for a in np.linspace(0,2*math.pi,25,endpoint=False):
                    for r in (1.03,1.25,1.46):
                        hs=base['zhits'](shell,r*math.cos(a),y+r*math.sin(a))
                        assert any(abs(v-(screw_z+r-1.50))<.006 for v in hs),(size,style,r,hs)
                end_peak=0.
                for xx in np.linspace(-INSERT_LENGTH/2,INSERT_LENGTH/2,43):
                    for dy in np.linspace(-radius,radius,23):
                        if math.hypot(max(abs(xx)-spine,0),dy)>radius:continue
                        hits=base['zhits'](shell0,xx,y+dy)
                        # The R7 screw face fills the existing countersink to the original skin datum.
                        top=datum if math.hypot(xx,dy)<=1.51 else hits[-1]
                        cap_hits=base['zhits'](installed,xx,y+dy)
                        if cap_hits:end_peak=max(end_peak,cap_hits[-1]-top)
                        if math.hypot(xx,dy)>2.65:
                            wall=base['zhits'](shell,xx,y+dy)
                            min_skin=min(min_skin,wall[-1]-wall[-2])
                local_peaks.append(end_peak)
            assert all(.59<h<.61 for h in local_peaks),local_peaks
            assert interference<.001 and .65<min_skin<1 and min_bond_area>5,(min_skin,interference,min_bond_area)
            results[f'{size}-{style}']=dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                volume_added_mm3=round(added,6),removal_outside_cutters_mm3=round(removed,6),
                bounding_box_change_mm=round(float(envelope),6),insert_shell_overlap_mm3=round(interference,6),
                rounded_foot_rise_above_local_surface_mm=[round(v,3) for v in local_peaks],min_sampled_floor_web_mm=round(min_skin,3),
                supported_insert_area_mm2=round(min_bond_area,2), mounting_screw_length_mm=screw_length, nominal_thread_engagement_mm=round(2.50-(screw_z-screw_length),2),
                nominal_blind_tip_margin_mm=round((screw_z-screw_length)-1.00,2))
            print(size,style,results[f'{size}-{style}'],flush=True)
    info=dict(pocket_mm=[6.00,3.00,DEPTH],insert_mm=[INSERT_LENGTH,INSERT_WIDTH,INSERT_HEIGHT],
        per_side_fit_mm=PER_SIDE,modeled_adhesive_mm=BOND_ALLOWANCE,nominal_head_below_floor_mm=MOUNT_SETDOWN-DEPTH,
        mounts_xy_mm=base['mounts'],variants=results)
    (out/'validation/recess-fit-r10.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    build(*[Path(s).resolve() for s in sys.argv[1:]])
