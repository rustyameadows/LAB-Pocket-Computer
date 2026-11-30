"""Verify the host PCB against the cartridge and the active R2 baseline, in KiCad coordinates."""
import sys, json, collections, csv, subprocess, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
repo,out=map(lambda s:Path(s).resolve(),sys.argv[1:3])
files=out/'layout';valid=out/'validation';stem='LAB-40-M2-r3'
b=k.LoadBoard(str(files/(stem+'.kicad_pcb')))
parent=repo/'hardware/rev-4/top-switch-sd-r2'
prev=k.LoadBoard(str(next((parent/'layout').glob('*.kicad_pcb'))))
def xy(f):return [round(i/1e6,6) for i in f.GetPosition()]
def center(f):return [*xy(f),f.GetOrientationDegrees(),f.IsFlipped()]
fp={f.GetReference():f for f in b.GetFootprints()}
def sku(f):return f.GetFieldText('LCSC') if f.GetField('LCSC') else ''
with tempfile.TemporaryDirectory() as tmp:
    net=Path(tmp)/'net.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(net),str(files/(stem+'.kicad_sch'))],check=True)
    doc=ET.parse(net)
nets={n.get('name'):{(v.get('ref'),v.get('pin')) for v in n} for n in doc.findall('.//nets/net')}
def endpoints(net, *ends):assert set(ends)<=nets[net],(net,ends)
endpoints('PACK_POS',('J901','1'),('U11','2'),('U11','3'),('U13','2'))
endpoints('PACK_TS',('J902','1'),('U11','1'))
endpoints('GND',('J903','1'),('D915','3'),('R26','2'))
endpoints('CHG_ISET',('R901','1'),('R26','1'),('U11','16'))
endpoints('PACK_RATE',('J904','1'),('R901','2'))
for net,contact,gpio,esd,res in [('PACK_SDA','J915','3','1','R915'),('PACK_SCL','J916','4','2','R916')]:
    endpoints(net,(contact,'1'),('U2',gpio),('D915',esd),(res,'2'))
    endpoints('3V3',(res,'1'))
posts=['H41','H42','H43','H901','H902']
for ref in posts:
    f=fp[ref];assert f.GetValue()=='SMTWE2020MTJ' and sku(f)=='C2928177'
    assert f.IsFlipped()==(ref in ['H901','H902'])
    assert doc.find(".//components/comp[@ref='"+ref+"']/fields/field[@name='LCSC']").text=='C2928177'
contact_data=json.loads((repo/'hardware/rev-4/battery-cartridge-r7/validation/contact-datums-r7.json').read_text())
for row in contact_data:
    f=fp[row['host']];assert xy(f)==[row['host_x'],row['host_y']] and f.IsFlipped()
    assert f.FindPadByNumber('1').GetNetname()==row['net']
assert not ({'J905','W905','W906','U701'}&fp.keys())
changes={}
for f in prev.GetFootprints():
    r=f.GetReference()
    if r in fp and center(f)!=center(fp[r]):changes[r]=[center(f),center(fp[r])]
assert set(changes)=={'H42','C404','C418','R15'},changes
assert fp['R26'].GetValue()=='3.40k'
group=collections.defaultdict(list)
for ref,f in fp.items():
    part=f.GetFieldText('MPN') if f.GetField('MPN') else ''
    group[(f.GetValue(),part,f.GetFPIDAsString(),sku(f))].append(ref)
with (valid/'populated-footprints-r3.csv').open('w') as file:
    writer=csv.writer(file,lineterminator='\n');writer.writerow(['Designators','Value','MPN','Footprint','LCSC in layout','Quantity'])
    for part,refs in sorted(group.items(),key=lambda item:sorted(item[1])[0]):writer.writerow([','.join(sorted(refs)),*part,len(refs)])
placements={}
for ref,f in fp.items():
    bb=f.GetBoundingBox(False,False)
    placements[ref]=dict(xy=xy(f),rear=f.IsFlipped(),bounds=[v/1e6 for v in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]])
(valid/'physical-placement-r3.json').write_text(json.dumps(placements,sort_keys=True)+'\n')
b.BuildConnectivity()
drc=json.loads((valid/'drc-r3.json').read_text());erc=json.loads((valid/'erc-r3.json').read_text())
assert not drc['schematic_parity'] and not any(v['violations'] for v in erc['sheets'])
assert [v['type'] for v in drc['violations']]==['npth_inside_courtyard']
assert {'H901','J501'}=={i['description'].split()[-1] for i in drc['violations'][0]['items']}
outdata=dict(parent='top-switch-sd-r2',kicad=drc['kicad_version'],layer_count=b.GetCopperLayerCount(),track_and_via_count=len(b.GetTracks()),ratsnest_all=b.GetConnectivity().GetUnconnectedCount(False),drc_reported_opens=len(drc['unconnected_items']),parity=0,erc=0,rule_errors=drc['violations'],footprints=len(fp),position_changes_vs_r2=changes,verified_cartridge_contacts=contact_data,verified_posts={r:xy(fp[r]) for r in posts})
(valid/'host-check-r3.json').write_text(json.dumps(outdata,indent=2)+'\n')
print(outdata['footprints'],'footprints;',outdata['ratsnest_all'],'open connections')
