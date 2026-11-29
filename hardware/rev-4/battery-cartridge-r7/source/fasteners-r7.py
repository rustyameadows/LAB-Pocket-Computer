"""Check the installed screw and captured nut envelopes against the protected cell and cap."""
from pathlib import Path
import json,sys,runpy,math
g=runpy.run_path(str(Path(__file__).with_name('geometry-r7.py')))
out=Path(sys.argv[1]);d=out/'mechanical';report={}
for kind,(_,_,_,_,_,dz) in g['cells'].items():
    slim=kind=='batteryspace'
    pl=g['load'](d/f'{kind}-base-r7.stl');cell=g['cellbody'](kind)
    hostlen=8 if slim else 10
    crownseat=13.30-dz
    def volume(a,b):return abs((a^b).volume())
    hardware=[]
    for x,y in g['mounts']:
        hardware.append(g['cyl'](x,y,crownseat-hostlen,hostlen-.7,.80))
    for x,y in g['closures'](slim):
        hardware.append(g['cyl'](x,y,.98,6.05-.98,1.00))
        nut=g['M'].cylinder(1.6,4/math.sqrt(3),4/math.sqrt(3),6).rotate((0,0,30)).translate((x,y,4.13))
        hardware.append(nut-g['cyl'](x,y,4,2,1))
    result={'pouch_hardware_intersection_mm3':round(max(volume(a,cell) for a in hardware),6),
            'base_hardware_intersection_mm3':round(max(volume(a,pl) for a in hardware),6),
            'screw_nominal_engagement_mm':round(2.50-(crownseat-hostlen),2),
            'blind_tip_margin_mm':round(crownseat-hostlen-1.,2)}
    for s in ('hills','dunes'):
        sh=g['load'](d/f'{"slim" if slim else "standard"}-{s}-shell-r7.stl')
        result[s+'_hardware_intersection_mm3']=round(max(volume(a,sh) for a in hardware),6)
    assert all(val<.005 for name,val in result.items() if 'intersection' in name),result
    report[kind]=result
(out/'validation/fasteners-r7.json').write_text(json.dumps(report,indent=2)+'\n')
