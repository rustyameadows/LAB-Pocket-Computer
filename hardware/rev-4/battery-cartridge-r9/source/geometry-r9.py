"""Cut two small, vertical-wall pill pockets into the original R7 shells."""
from pathlib import Path
import hashlib, json, math, runpy, sys
import numpy as np
import manifold3d as md

INSERT_LENGTH = 19.6
INSERT_WIDTH = 4.
PER_SIDE = .15
DEPTH = .60
INSERT_THICKNESS = .48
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
    insert=capsule(spine,[(0,radius-.06),(.08,radius),(INSERT_THICKNESS-.04,radius),(INSERT_THICKNESS,radius-.04)])
    foot=dest/'LAB-40-starter-insert-r9.stl'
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
        cone=cyl(0,0,screw_z-.51,.59,.99,1.58)
        relief=cyl(0,0,screw_z+.08,DEPTH+1,1.58)
        one_cut=well+cone+relief
        for style in ('hills','dunes'):
            src=r7/'mechanical'/f'{size}-{style}-shell-r7.stl'
            shell0=base['load'](src)
            cut=md.Manifold.batch_boolean([one_cut.translate((0,y,0)) for x,y in base['mounts']],md.OpType.Add)
            p=dest/f'LAB-40-{size}-{style}-recess-r9.stl'
            old['write_shell'](shell0-cut,p)
            shell=base['load'](p)
            assert len(shell.decompose())==1
            added=abs((shell-shell0).volume())
            removed=abs(((shell0-shell)-cut).volume())
            envelope=np.max(np.abs(np.array(shell.bounding_box())-shell0.bounding_box()))
            assert added<.0001 and removed<.001 and envelope<.0001,(added,removed,envelope)
            min_skin=10.;min_sink=10.;interference=0.
            for x,y in base['mounts']:
                installed=insert.translate((0,y,floor+BOND_ALLOWANCE))
                interference=max(interference,abs((installed^shell).volume()))
                head=cyl(0,y,screw_z-.70,.70,.8,1.50)
                shaft=cyl(0,y,screw_z-screw_length,screw_length-.70,.8)
                assert abs(((head+shaft)^shell).volume())<.001
                assert not base['zhits'](shell,0,y)
                # Check full circumferential bearing on the lowered screw seat, including the slim screw boss.
                for a in np.linspace(0,2*math.pi,25,endpoint=False):
                    for r in (1.03,1.25,1.46):
                        hs=base['zhits'](shell,r*math.cos(a),y+r*math.sin(a))
                        assert any(abs(v-(screw_z+r-1.50))<.006 for v in hs),(size,style,r,hs)
                for xx in np.linspace(-INSERT_LENGTH/2,INSERT_LENGTH/2,43):
                    for dy in np.linspace(-radius,radius,23):
                        if math.hypot(max(abs(xx)-spine,0),dy)>radius:continue
                        hits=base['zhits'](shell0,xx,y+dy)
                        # The R7 screw face fills the existing countersink to the original skin datum.
                        top=datum if math.hypot(xx,dy)<=1.51 else hits[-1]
                        min_sink=min(min_sink,top-(floor+BOND_ALLOWANCE+INSERT_THICKNESS))
                        if math.hypot(xx,dy)>2.65:
                            wall=base['zhits'](shell,xx,y+dy)
                            min_skin=min(min_skin,wall[-1]-wall[-2])
            assert min_sink>.04 and interference<.001 and min_skin>.54,(min_sink,min_skin,interference)
            results[f'{size}-{style}']=dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                volume_added_mm3=round(added,6),removal_outside_cutters_mm3=round(removed,6),
                bounding_box_change_mm=round(float(envelope),6),insert_shell_overlap_mm3=round(interference,6),
                min_sampled_insert_setback_mm=round(min_sink,3),min_sampled_floor_web_mm=round(min_skin,3),
                mounting_screw_length_mm=screw_length, nominal_thread_engagement_mm=round(2.50-(screw_z-screw_length),2),
                nominal_blind_tip_margin_mm=round((screw_z-screw_length)-1.00,2))
            print(size,style,results[f'{size}-{style}'],flush=True)
    info=dict(pocket_mm=[19.90,4.30,DEPTH],insert_mm=[INSERT_LENGTH,INSERT_WIDTH,INSERT_THICKNESS],
        per_side_fit_mm=PER_SIDE,modeled_adhesive_mm=BOND_ALLOWANCE,nominal_head_below_floor_mm=MOUNT_SETDOWN-DEPTH,
        mounts_xy_mm=base['mounts'],variants=results)
    (out/'validation/recess-fit-r9.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    build(*[Path(s).resolve() for s in sys.argv[1:]])
