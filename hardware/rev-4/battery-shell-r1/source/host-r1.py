"""Build the 4 inch host variant from the last carrier board and its V4 schematics."""
from pathlib import Path
import json,re,runpy
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
v4=root.parent/'battery-cartridge-r4'
out=root/'electrical/40'
prev=v4/'electrical/40'
old='LAB-Pocket-S31-40-battery-v4'
name='LAB-40-battery-shell-r1'
sid_old=None
for src in prev.iterdir():
    if src.suffix not in ('.kicad_sym','.kicad_sch','.kicad_pro') and src.name not in ('fp-lib-table','sym-lib-table'):continue
    data=src.read_text().replace(old,name).replace('S31_40-battery-v4','S31_40-battery-shell-r1')
    if src.name==old+'-pack-interface.kicad_sch':continue
    data=data.replace('J901–J904 mate to the removable battery terminal board. See Battery contact interface.','J905 accepts the protected 1S battery. W905/W906 connect the pouch temperature sensor.')
    data=data.replace('R26 sets 403 mA nominal. Large packs strap the RATE branch for 892 mA.','R26 sets 890 mA nominal for either approved cell.')
    data=data.replace('Jauch 246524, 1S protected pouch. Fixed 4.2 V charger. RT1 is bonded to the pouch inside the cartridge and returns through the spring interface.','Protected 1S pouch, fixed 4.2 V charger. RT1 attaches to the pouch and returns to the PCB at W905/W906.')
    if src.name.endswith('-power.kicad_sch'):
        data=re.sub(r'^\(symbol .*?"Reference" "R26"[^\n]+',lambda m:m[0].replace('"2.21k"','"1k"').replace('CRCW06032K21FKEA','CRCW06031K00FKEA'),data,flags=re.M)
        data=data.replace('"LP735977JH"','"Jauch 246524 or Adafruit 328"').replace('"LP735977JH+PCM+2 WIRES 70MM"','"See battery assembly variant"').replace('/../datasheets/LP735977JH.pdf','/../../references/Jauch-246524-2025-r1.pdf')
    if src.name==old+'.kicad_sch':
        line=next(s for s in data.splitlines() if '"Battery contact interface"' in s)
        sid_old=re.search(r'\(uuid ([\w-]+)\)',line)[1]
        data=data.replace('"Battery contact interface"','"Wired battery service bay"')
    (out/src.name.replace(old,name).replace('S31_40-battery-v4','S31_40-battery-shell-r1')).write_text(data)
sch=runpy.run_path(str(root.parent/'s31-r1/source/build-schematics-r1.py'))
common=runpy.run_path(str(root.parent/'battery-cartridge-r2/source/electronics-v2.py'))
pcb=v4/'studies/screen-posts-r1/hardware/LAB-40-screen-posts-r1.kicad_pcb'
b=k.LoadBoard(str(pcb))
def point(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p):return tuple(round(v/1e6,5) for v in p)
def refval(ref):return b.FindFootprintByReference(ref)
def trace(net,layer,pts,w):common['track'](b,net,layer,pts,w)
def via(net,x,y):common['via'](b,net,x,y,.65,.30)
for ref in ['J901','J902','J903','J904','R901']:b.Delete(refval(ref))
for t in list(b.GetTracks()):
    n=t.GetNetname(); a,c=xy(t.GetStart()),xy(t.GetEnd())
    if n=='PACK_RATE' or (n=='CHG_ISET' and any(x>97 for x,y in [a,c])) or (
        n in ['PACK_POS','PACK_TS','GND'] and t.GetLayer()==k.B_Cu and min(a[1],c[1])>=162.69
        and max(a[1],c[1])<=176.15 and min(a[0],c[0])>=98.24 and max(a[0],c[0])<=105.81):
        b.Delete(t)
r=refval('R26');r.SetValue('1k')
if r.HasField('MPN'):r.GetField('MPN').SetText('CRCW06031K00FKEA')
head=common['ph'];sense='LAB-Battery:Sensor-land';stand=common['fix']
# Keep schematic and board net mapping together.
def part(ref,mpn,fp,pins,ds):
    return common['props'](ref,mpn,fp,[[num,label,'passive',net] for num,label,net in pins],ds)
defs=[part('J905','S2B-PH-SM4-TB(LF)(SN)',head,[('1','Protected +','PACK_POS'),('2','Return','GND'),('MP','Hold-down',None)],'JST-PH-series-r1.pdf')]
for ref,n in [('W905','PACK_TS'),('W906','GND')]:
    defs.append(part(ref,'Sensor lead land',sense,[('1','RT1 lead',n)],'Semitec-JT-v2.pdf'))
for ref in ('H901','H902'):
    defs.append(part(ref,'97730256330R',stand,[('1','Mechanical',None)],'Wurth-97730256330R-v2.pdf'))
proj=out/(name+'.kicad_sch');m=proj.read_text()
rid=re.search(r'\(uuid ([\w-]+)\)',m)[1]
leaf=name+'-pack-interface';lib={}
sid=sch['draw_parts'](dict(parts=defs,title='Wired battery service bay',notes=['J905.1 is pack positive on the KiCad JST footprint. J905.2 is ground. Both cells use this power inlet.',
 'RT1 is attached to the battery and wired to W905 and W906. The passive cover lifts clear.',
 'Both variants share R26 = 1.00k. The 1200 mAh cell is outside this revision.']),leaf,name,rid,lib,'Shell40',out)
proj.write_text(m.replace(sid_old,sid))
(out/'Shell40-r1.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(lib.values())+')\n')
tbl=out/'sym-lib-table'
tbl.write_text(tbl.read_text().rstrip()[:-1]+' (lib (name "Shell40")(type "KiCad")(uri "${KIPRJMOD}/Shell40-r1.kicad_sym")(options "")(descr "")))\n')
sh=out/(leaf+'.kicad_sch');sh.write_text(sh.read_text().replace('4 · S31 study R1','4 inch battery shell R1'))
j=common['stock'](b,'J905',head,(110,166.25),True,-90)
j.SetValue(defs[0]['mpn'])
model=j.Models()[0]
model.m_Filename='${KIPRJMOD}/../shell-r1.3dshapes/S2B-PH-SM4-envelope-r1.wrl'
for p in j.Pads():
    if p.GetNumber() in ['1','2']:p.SetNet(b.FindNet('PACK_POS' if p.GetNumber()=='1' else 'GND'))
for ref,px,n in [('W905',95.5,'PACK_TS'),('W906',92.2,'GND')]:
    f=k.FootprintLoad(str(v4/'electrical/LAB-Battery.pretty'),'Sensor-land')
    b.Add(f);f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT);f.SetPosition(point(px,164))
    f.SetFPID(k.LIB_ID('LAB-Battery','Sensor-land'));f.SetReference(ref);f.SetValue('Sensor lead land')
    f.Value().SetVisible(False);f.Reference().SetVisible(False);f.FindPadByNumber('1').SetNet(b.FindNet(n))
for item in defs:
    ref=item['ref'];refval(ref).SetPath(k.KIID_PATH('/'+sid+'/'+sch['uid'](name+'/component/'+ref)))
# Direct board-level routes return to the existing charger fanout.
trace('PACK_POS',k.B_Cu,[(107.15,165.25),(105.8,165.25),(104.65,166.4),(104.65,171.8),(105.8,172.95),(105.8,176.15)],.78)
trace('GND',k.B_Cu,[(107.15,167.25),(108,168.1)],.78)
via('GND',108,168.1)
trace('GND',k.In4_Cu,[(108,168.1),(107.45,168.1),(99.4,176.15)],.78)
trace('GND',k.B_Cu,[(92.2,164),(92.2,165.5)],.55)
via('GND',92.2,165.5)
trace('GND',k.In4_Cu,[(92.2,165.5),(92.2,168.95),(99.4,176.15)],.55)
trace('PACK_TS',k.B_Cu,[(95.5,164),(96.7,165.2),(96.7,170.25),(102.6,176.15)],.26)
# Protect the whole bed except the real underside mounting and service footprints.
for z in list(b.Zones()):
    if z.GetZoneName().startswith('V4 flat pack bed'):b.Delete(z)
limits=(69.3,74,132.7,172); exceptions=[]
for ref in ('H901','H902','W905','W906','J905'):
    bb=refval(ref).GetBoundingBox(False,False)
    exceptions.append((bb.GetLeft()/1e6-.30,bb.GetTop()/1e6-.30,bb.GetRight()/1e6+.30,bb.GetBottom()/1e6+.30))
ys=sorted({limits[1],limits[3],*(y for a,t,c,d in exceptions for y in [t,d])})
for i,(y0,y1) in enumerate(zip(ys,ys[1:])):
    row=sorted((a,c) for a,t,c,d in exceptions if t<=(y0+y1)/2<=d);left=limits[0]
    for right,nxt in [*row,(limits[2],limits[2])]:
        if right>left+.001:
            z=k.ZONE(b);z.SetIsRuleArea(True);z.SetLayer(k.B_Cu)
            z.SetZoneName(f'Shell cell bed {i} at {left:.1f}');z.SetDoNotAllowFootprints(True)
            for setter in ('SetDoNotAllowTracks','SetDoNotAllowPads','SetDoNotAllowVias','SetDoNotAllowZoneFills'):getattr(z,setter)(False)
            ol=z.Outline();ol.NewOutline()
            for x,y in [(left,y0),(right,y0),(right,y1),(left,y1)]:ol.Append(point(x,y))
            b.Add(z)
        left=max(left,nxt)
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(str(out/(name+'.kicad_pcb')),b)
