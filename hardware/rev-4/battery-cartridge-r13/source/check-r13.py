"""Gauge exported STL files against the R4 host and loaded R7 cartridge components."""
from pathlib import Path
import itertools,json,math,runpy,sys
import numpy as np
import manifold3d as m
import trimesh
b=runpy.run_path(str(Path(__file__).with_name('build-r13.py')))
repo,out=map(Path,sys.argv[1:])
host,r7,g=b['setup'](repo)
load,box,cyl,vol=g['load'],b['box'],b['cyl'],b['volume']
M=m.Manifold
harness=runpy.run_path(str(r7/'source/harness-r7.py'))['parts']
root=out/'mechanical'
rear=load(host/'print/two-piece-dummy-r1/LAB-40-R4-rear-dummy-r1.stl').translate((-40,-69,-.8))
contacts=json.loads((r7/'validation/contact-datums-r7.json').read_text())
report={}
for kind in ('adafruit328','jauch','batteryspace'):
    slim=kind=='batteryspace'
    size='slim' if slim else 'standard'
    lid=load(root/f'{size}-dunes-lid-r13.stl')
    base=load(root/f'{kind}-contact-base-r13.stl')
    previous=load(host/f'mechanical/{size}-dunes-lid-r4.stl')
    oldbase=load(host/f'mechanical/{kind}-contact-base-r4.stl')
    cell=load(r7/f'mechanical/{kind}-protected-pack-gauge-r7.stl')
    board=g['terminal']()
    bits,wires,_=harness(kind)
    checks={}
    def check(name,a,z):
        checks[name]=round(vol(a^z),6)
    check('lid to base',lid,base)
    check('lid to R4 rear print',lid,rear)
    check('base to R4 rear print',base,rear)
    for part,label in [(base,'base'),(lid,'lid')]:
        for nm,obj in {'cell':cell,'terminal PCB':board,**bits,**wires}.items():
            check(label+' to '+nm,part,obj)
    for sign in (-1,1):
        pose=lambda part: b['place'](part,sign,slim)
        nut=pose(b['nut_gauge'](sign))
        for dz in (0,1,3,8):
            check(f'nut drop {sign} {dz}',base,nut.translate((0,0,dz)))
        screwN=b['screw_gauge'](sign)
        metal=nut-pose(b['side'](b['axial'](44.,48.,.81),sign))
        for dia,L in itertools.product((2.75,3.),(3.8,4.2)):
            screw=pose(b['screw_gauge'](sign,L,dia/2))
            for name,obj in {'base':base,'lid':lid,'cell':cell,'nut':metal,**wires}.items():
                check(f'closure {sign} {dia} {L} to '+name,screw,obj)
        # Simulate inserting the screw horizontally from the outside on the loose pack.
        sweep=pose(screwN+b['side'](b['axial'](b['FACE'],b['FACE']+8,1.50),sign))
        check(f'screw insertion through wall {sign}',lid,sweep)
    for x,y in g['mounts']:
        head=8.55 if slim else 10.30
        length=7 if slim else 9
        fast=g['cyl'](x,y,head-length,length-.70,.8)+g['cyl'](x,y,head-.70,.70,.8,1.50)
        check('mount vs tray '+str(y),fast,base)
        check('mount vs shell '+str(y),fast,lid)
        check('mount vs cell '+str(y),fast,cell)
    for dz in (0,.10,.30,.8,1.6,3.2,6.,12.):
        check(f'shell lifts vertically {dz}',lid.translate((0,0,dz)),base)
    # Same six contact windows, seat, retaining ears and unobstructed card insertion.
    for row in contacts:
        window=box(row['pack_x'],row['pack_y'],3.04,4.30,0,2.3)
        checks['unchanged '+row['net']]=round(vol((base-oldbase)^window)+vol((oldbase-base)^window),6)
    for dy in np.linspace(0,1.15,8):
        check(f'terminal slide {dy:.2f}',base,board.translate((0,dy,0)))
    cell_install=M.batch_hull([cell,cell.translate((0,0,14))])
    check('straight pouch insertion past all four posts',cell_install,base)
    # A T-shaped terminal board is concave. Sweep each of its three rectangles
    # individually to avoid filling the open corners with a convex hull.
    insertion=g['block'](0,-40.08+1.15,59.2,5.2,1.50,16.)
    for sg in (-1,1):
        insertion+=g['block'](sg*27.05,-43.95+1.15,5.10,6.1,1.50,16.)
    check('terminal vertical insertion from above',insertion,base)
    assert all(abs(lid.bounding_box()[i]-previous.bounding_box()[i])<.001 for i in range(6))
    ceiling=8.36 if slim else 10.11
    mask=box(0,0,80,110,ceiling+.015,16)
    checks['exterior above cavity roof delta']=round(vol((previous-lid)^mask)+vol((lid-previous)^mask),6)
    # Behind each pill there is still a short washer seat. Gauge the actual contact
    # area opposed to the new support and its nominal axial clearance at both ends.
    bearing=ceiling-.80; supports=[]
    for x,y in g['mounts']:
        patch=cyl(x,y,2,13,2.54).slice(3)
        seat=lid.slice(bearing+.015)^base.slice(bearing-.07)^patch
        supports.append(round(seat.area(),2))
    assert min(supports)>3.0,supports
    # Geometry only; threaded cylinders and screw tolerances are gauges.
    r={'intersection_mm3':checks,'mount_bearing_mm2':supports,'mount_bearing_gap_mm':.04,
       'complete_pack_depth_mm':round(lid.bounding_box()[5]-.05,3),
       'end_lug_to_cell_min_gap_mm':min(round(b['place'](b['lug'](s),s,slim).min_gap(cell,20),3) for s in (-1,1)),
       'closure_tip_to_cell_min_gap_mm':min(round(b['place'](b['screw_gauge'](s,4.20,2.75/2),s,slim).min_gap(cell,20),3) for s in (-1,1)),
       'board_mount_length_mm':length,'board_mount_engagement_mm':round(2.5-(head-length),2),
       'board_mount_blind_margin_mm':round((head-length)-1,2),'lid_max_free_boss_depth_mm':.80}
    report[kind]=r
    print(kind,'max',sorted(checks.items(),key=lambda kv:-kv[1])[:6], 'areas',supports,'gaps',r['end_lug_to_cell_min_gap_mm'],r['closure_tip_to_cell_min_gap_mm'],flush=True)
(out/'validation/fit-r13.json').write_text(json.dumps(report,indent=2)+'\n')
assert max(max(v['intersection_mm3'].values()) for v in report.values())<.005
