"""Check the exported snap pack and a prescribed elastic insertion path (millimetres)."""
import json
from pathlib import Path
import runpy
import sys
import numpy as np

repo,out=map(Path,sys.argv[1:])
b=runpy.run_path(str(Path(__file__).with_name('build-r14.py')))
host,r7,g,tools=b['load_tools'](repo)
box,vol=tools['box'],tools['volume']
lid,base=[g['load'](out/'mechanical'/name) for name in ('standard-dunes-snap-lid-r14.stl','standard-snap-base-r14.stl')]
reference=g['load'](host/'mechanical/standard-dunes-lid-r4.stl')
r13=repo/'hardware/rev-4/battery-cartridge-r13/mechanical'
old_lid=g['load'](r13/'standard-dunes-lid-r13.stl')
old_base=g['load'](r13/'adafruit328-contact-base-r13.stl')
rear=g['load'](host/'print/two-piece-dummy-r1/LAB-40-R4-rear-dummy-r1.stl').translate((-40,-69,-.8))
blank_lid,blank_base=b['blank_parts'](repo)
res={}
def clear(key,solid):
    v=round(vol(solid),6)
    assert v<.001,(key,v)
    res[key]=v
def same(key,one,two,region):
    clear(key,((one-two)+(two-one))^region)
clear('seated lid to base',lid^base)
clear('seated lid to existing board',lid^rear)
clear('base to existing board',base^rear)
for sign in (-1,1):
    same(f'original uninterrupted end face {sign}',lid,reference,
         box(0,sign*48.60,58,1.20,1.59,9.20))
    for dz in (0,.30,.75,1.25,1.75,2.25,3.,4.5,8.,12.):
        clear(f'base to moving shell outside tongues {sign} {dz}',lid.translate((0,0,dz))^blank_base)
        clear(f'flexure to plain wall {sign} {dz}',b['prism'](b['SPRING'],b['WIDTH'],sign)^blank_lid.translate((0,0,dz)))
    interference=b['prism'](b['SPRING'],b['WIDTH'],sign)^lid.translate((0,0,1.0))
    assert vol(interference)>.1, f'no retention at end {sign}'
    # At rest there is a continuous shell wall outside the internal detent.
    hits=lid.ray_cast((b['SNAP_X']*sign,50*sign,6.75),(b['SNAP_X']*sign,40*sign,6.75))
    assert len(hits)==2 and abs(hits[0].position[1]-sign*49)<.01
for x,y in g['mounts']:
    same(f'R13 pill and mounting hole {y}',lid,old_lid,box(x,y,6.6,5.2,2.63,14.1))
    same(f'R13 bearing sleeve {y}',base,old_base,box(x,y,5.3,5.3,.05,9.32))
    screw=g['cyl'](x,y,1.30,8.30,.8)+g['cyl'](x,y,9.60,.70,.8,1.50)
    clear(f'M1.6 board screw in lid {y}',lid^screw);clear(f'M1.6 board screw in base {y}',base^screw)
same('Dunes crown',lid,reference,box(0,0,100,140,10.14,18))
for row in json.loads((r7/'validation/contact-datums-r7.json').read_text()):
    same('terminal '+row['net'],base,old_base,box(row['pack_x'],row['pack_y'],3.04,4.30,0,2.3))

# Evaluate profiles at every vertex and moving corner. In these aligned planar
# ribs, horizontal penetration determines the inward spring travel required.
def bound(poly,z,outer):
    result=[]
    for (y0,z0),(y1,z1) in zip(poly,[*poly[1:],poly[0]]):
        if z0==z1 or z<min(z0,z1)-1e-7 or z>max(z0,z1)+1e-7:continue
        result.append(y0+(y1-y0)*(z-z0)/(z1-z0))
    return (max(result) if outer else min(result)) if result else None

spring,ridge=b['SPRING'],b['RIDGE']
load_z=7.45; length=load_z-b['ROOT_Z']
def bend(z):
    u=max(0,(z-b['ROOT_Z'])/length)
    return u*u*(3-u)*.5 if u<=1 else 1+1.5*(u-1)
curve=[]
for lift in np.linspace(0,3.2,321):
    samples=list(np.arange(5.8,8.451,.015))+[z for _,z in spring]+[z+lift for _,z in ridge]
    required=0.
    for z in samples:
        outer=bound(spring,z,True); inner=bound(ridge,z-lift,False)
        if outer is not None and inner is not None:
            required=max(required,(outer-inner)/bend(z))
    curve.append(round(required,5))
peak=max(curve)
assert .33<peak<.43 and curve[0]==0 and curve[-1]==0
engaged=np.flatnonzero(np.array(curve)>.001)
print("Working interval",engaged[0]*.01,engaged[-1]*.01,"peak motion",peak, flush=True)
assert 0 < engaged[0]*.01 < .30
assert np.all(np.diff(engaged)==1) and engaged[-1] < len(curve)-1
# Check the swept flexure stays clear of retained base features with an inward
# travel allowance at each latch. Ignore the deliberately merged root zone.
for sign in (-1,1):
    sweep=box(sign*b['SNAP_X'],sign*46.35,8.15,2.77,1.78,8.51)
    clear(f'free inward travel at end {sign}',blank_base^sweep)
res['snap']={'hook_overlap_mm':round(b['NOSE']-b['RIDGE_IN'],2),'max_required_inward_motion_mm':round(peak,3),
    'initial_free_vertical_travel_mm':round(engaged[0]*.01,2),'motion_clear_above_mm':round((engaged[-1]+1)*.01,2),
    'flexure_width_mm':b['WIDTH'],'flexure_thickness_mm':round(b['BEAM_OUT']-b['BEAM_IN'],2),
    'modeled_elastic_path':'prescribed cantilever shape; retention force and printed-material endurance require bench testing'}
res['depth_mm']=round(lid.bounding_box()[5]-base.bounding_box()[2],2)
res['board_mount']='2 x M1.6 x 9 mm in existing host posts'
print(json.dumps({k:v for k,v in res.items() if not isinstance(v,(int,float)) or v},indent=2))
(out/'validation/fit-r14.json').write_text(json.dumps(res,indent=2)+'\n')
