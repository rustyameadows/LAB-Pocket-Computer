"""Fork the four-inch R2 and fit five real M2 mounting posts at the existing datums."""
import json, os, re, shutil, sys, uuid
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
repo,out=[Path(v).resolve() for v in sys.argv[1:]]
root=repo/'hardware/rev-4'
parent=root/'top-switch-sd-r2'
old='LAB-40-top-switch-r2'
stem='LAB-40-M2-r3'
dest=out/'layout'
mpn='SMTWE2020MTJ'
fp_id='PocketMounts:'+mpn
sheet=stem+'-pack-interface.kicad_sch'
library=dest/'PocketMounts.pretty'
library.mkdir(exist_ok=True,parents=True)
def uid(tag):return str(uuid.uuid5(uuid.NAMESPACE_URL,'lab-pocket/4inch/m2-r3/'+tag))
def prop(text,name,value):
    return re.sub(r'(\(property "'+name+r'" )"[^"]*"',lambda m:m[1]+'"'+value+'"',text)
pdf='${KIPRJMOD}/../references/Sinhoo-SMTWE2020MTJ-r3.pdf'
for name in ['libraries','datasheets','LAB-Battery.pretty','LAB-Locked.pretty','shell-r1.3dshapes','LAB-Battery.3dshapes']:
    link=out/name
    if not link.is_symlink():link.symlink_to(os.path.relpath(root/'locked-40-r1'/name,out),target_is_directory=True)
for file in (parent/'references').glob('*.pdf'):shutil.copy2(file,out/'references'/file.name)
shutil.copytree(parent/'layout/LAB-study-r1.pretty',dest/'LAB-study-r1.pretty',dirs_exist_ok=True)
sheetpath=None
for file in (parent/'layout').iterdir():
    if file.suffix not in ('.kicad_sch','.kicad_sym','.kicad_dru','.kicad_pro') and file.name not in ['fp-lib-table','sym-lib-table']:continue
    s=file.read_text().replace(old,stem)
    if file.name=='fp-lib-table':
        s=s.strip()[:-1]+' (lib (name "PocketMounts")(type "KiCad")(uri "${KIPRJMOD}/PocketMounts.pretty")(options "")(descr "")))\n'
    if file.name.endswith('-pack-interface.kicad_sch'):
        sheetpath=re.search(r'\(instances \(project "[^"]+" \(path "/[^/]+/([^"]+)"',s)[1]
        continue
    if file.suffix=='.kicad_sch':
        s=s.replace('4 · S31 battery V4','Main 4-inch R3')
        s='\n'.join(line for line in s.split('\n') if not line.startswith('(text "Quectel L96, antenna link and serial voltage divider"'))
        s=s.replace('Wired battery service bay','Six-contact battery cartridge').replace('JST side-entry battery socket','Six battery contacts').replace('bonded pack harness','six-contact pack')
        s=s.replace('J905 accepts the protected 1S battery. W905/W906 connect the pouch temperature sensor.','J901/J903 carry pack power. J902 returns the temperature reading and J904 selects charge current.')
        s=s.replace('RT1 attaches to the pouch and returns to the PCB at W905/W906.','RT1 is inside the cartridge and lands on the Pocket through J902 and J903.')
    if file.name.endswith('-power.kicad_sch'):
        s='\n'.join(l.replace('"1k"','"3.40k"').replace('CRCW06031K00FKEA','CRCW06033K40FKEA') if '"Reference" "R26"' in l else l for l in s.split('\n'))
    if file.name.endswith('-user-compute.kicad_sch'):
        for py,net in [(92.71,'PACK_SDA'),(95.25,'PACK_SCL')]:
            lab=f'(global_label "{net}" (shape bidirectional) (at 123.19 {py} 0) (effects (font (size .85 .85)) (justify left)) (uuid {uid(net+" label")}))'
            wire=f'(wire (pts (xy 119.38 {py}) (xy 123.19 {py})) (stroke (width 0)(type default)) (uuid {uid(net+" wire")}))'
            s=re.sub(r'\(no_connect \(at 119.38 '+str(py)+r'\) \(uuid [^)]*\)\)',wire+'\n'+lab,s)
    (dest/file.name.replace(old,stem)).write_text(s)
assert sheetpath
import runpy
draw=runpy.run_path(str(root/'s31-r1/source/build-schematics-r1.py'))
def partuid(ref):return draw['uid'](stem+'/component/'+ref)
pins={}
parts=[]
def component(ref,mpn,value,foot,datasheet,entries,code=None):
    pins[ref]=entries
    part=dict(ref=ref,mpn=mpn,value=value,footprint=foot,datasheet=datasheet,pins=entries)
    if code:part['lcsc']=code
    parts.append(part)
r7=root/'battery-cartridge-r7'
springs=json.loads((r7/'validation/contact-datums-r7.json').read_text())
for a in sorted(springs,key=lambda a:a['host']):
    ref=a['host'];net=a['net']
    component(ref,'S7121-42R','S7121-42R','LAB-Battery:Harwin-S7121-42R-v2','${KIPRJMOD}/../references/Harwin-S7121R-r3.pdf',[['1','Spring','passive',net]])
for ref,value,resistor_mpn,n1,n2 in [('R901','1.43k','CRCW06031K43FKEA','CHG_ISET','PACK_RATE'),('R915','4.7k','CRCW06034K70FKEA','3V3','PACK_SDA'),('R916','4.7k','CRCW06034K70FKEA','3V3','PACK_SCL')]:
    component(ref,resistor_mpn,value,'Resistor_SMD:R_0603_1608Metric','CRCW0603.pdf',[['1','1','passive',n1],['2','2','passive',n2]])
component('D915','TPD2EUSB30DRTR','TPD2EUSB30DRTR','Package_TO_SOT_SMD:Texas_DRT-3','TPD2EUSB30.pdf',[['1','IO1','passive','PACK_SDA'],['2','IO2','passive','PACK_SCL'],['3','GND','passive','GND']])
for ref in ['H41','H42','H43','H901','H902']:
    component(ref,'SMTWE2020MTJ','SMTWE2020MTJ',fp_id,pdf,[['1','Mechanical','passive',None]], 'C2928177')
page=Path(sheet).stem
lib={}
newid=draw['draw_parts'](dict(title='Six-contact battery cartridge',parts=parts,notes=['Positive, ground and the pack NTC connect through the springs.','Open RATE for the slim pack. A grounded strap selects the standard pack current.','The RP controls the private 3.3 V pack data bus.']),page,stem,'b147579f-4c35-5a31-b531-cca78c50f708',lib,'PocketPack',dest)
sch=dest/sheet
s=sch.read_text().replace('/'+newid,'/'+sheetpath).replace('4 · S31 study R1','Main 4-inch R3')
sch.write_text(s)
(dest/'PocketPack-r3.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(lib.values())+')\n')
tab=dest/'sym-lib-table';tab.write_text(tab.read_text().strip()[:-1]+' (lib (name "PocketPack")(type "KiCad")(uri "${KIPRJMOD}/PocketPack-r3.kicad_sym")(options "")(descr "")))\n')
shutil.copy2(r7/'references/Harwin-S7121R-r1.pdf',out/'references/Harwin-S7121R-r3.pdf')
# Sinhoo drawing references WE 9774020243R. The solder annulus is relieved around
# the NPTH to meet this host's existing copper-to-drill rule.
std=next(Path('/usr/share/kicad/footprints/Mounting_Wuerth.pretty').glob('*M2_H2mm_9774020243.kicad_mod'))
s=std.read_text().replace(std.stem,mpn)
s=re.sub(r'\(descr "[^"]*"','(descr "Sinhoo SMTWE2020MTJ, M2 x 0.4, 2 mm tall, 2.8 mm locating pilot"',s)
s=re.sub(r'\(tags "[^"]*"','(tags "Sinhoo M2 C2928177"',s)
# Use an annular custom land and four annular paste quadrants outside the clearance.
start=s.index('\n\t(pad ');end=s.index('\n\t(embedded_fonts',start)
import math
def quad(angle):
    pts=[]
    for r,a,b in [(2.57,8,82),(1.79,82,8)]:
        for n in range(33):
            t=math.radians(angle+a+(b-a)*n/32);pts.append((r*math.cos(t),r*math.sin(t)))
    th=math.radians(angle+45);x=2.16*math.cos(th);y=2.16*math.sin(th)
    xy=' '.join(f'(xy {px-x:.6f} {py-y:.6f})' for px,py in pts)
    return f'(pad "" smd custom (at {x:.6f} {y:.6f}) (size .12 .12) (layers "F.Paste") (options (clearance outline)(anchor circle)) (primitives (gr_poly (pts {xy}) (width 0)(fill yes))))'
pads='\n'.join([quad(i*90) for i in range(4)])
pads+='\n(pad "" np_thru_hole circle (at 0 0)(size 3 3)(drill 3)(layers "*.Cu" "*.Mask"))'
pads+='\n(pad "1" smd custom (at 2.2 0)(size .9 .9)(layers "F.Cu" "F.Mask")(options (clearance outline)(anchor circle))(primitives (gr_circle (center -2.2 0)(end 0 0)(width .9))))'
s=s[:start]+'\n'+pads+s[end:]
s=re.sub(r'\(model "[^"]*"','(model "${KIPRJMOD}/PocketMounts.pretty/SMTWE2020MTJ-r3.wrl"',s)
(library/(mpn+'.kicad_mod')).write_text(s)
b=k.LoadBoard(str(parent/'layout'/(old+'.kicad_pcb')))
keep=[]
for f in list(b.GetFootprints()):
    ref=f.GetReference()
    if ref not in ('H41','H42','H43','H901','H902'):
        f.SetSheetfile(f.GetSheetfile().replace(old,stem));continue
    mount=k.FootprintLoad(str(library),mpn);keep.append(mount)
    mount.SetFPID(k.LIB_ID('PocketMounts',mpn));mount.SetUuid(f.m_Uuid) if hasattr(mount,'SetUuid') else setattr(mount,'m_Uuid',f.m_Uuid)
    b.Add(mount)
    if f.IsFlipped():mount.Flip(mount.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
    mount.SetOrientation(f.GetOrientation());mount.SetPosition(f.GetPosition());mount.SetReference(ref);mount.SetValue(mpn)

    for key,val in [('MPN',mpn),('LCSC','C2928177'),('Datasheet',pdf)]:
        mount.SetField(key,val);mount.GetField(key).SetVisible(False)
    mount.Reference().SetVisible(False);mount.Value().SetVisible(False)
    mount.SetPath(k.KIID_PATH('/'+sheetpath+'/'+partuid(ref)))
    if ref=='H42':mount.SetPosition(k.VECTOR2I(k.FromMM(134.60),k.FromMM(36.5)))
    mount.SetSheetfile(sheet);mount.SetSheetname('Six-contact battery cartridge')
    net=f'unconnected-({ref}-Mechanical-Pad1)'
    item=b.FindNet(net)
    if not item:
        item=k.NETINFO_ITEM(b,net);b.Add(item);keep.append(item)
    for p in mount.Pads():
        if p.GetNumber()=='1':p.SetNet(item);p.SetPinFunction('Mechanical');p.SetPinType('passive+no_connect')
    b.Remove(f);keep.append(f)
def netinfo(name):
    n=b.FindNet(name)
    if not n:n=k.NETINFO_ITEM(b,name);b.Add(n);keep.append(n)
    return n
for ref in ['J905','W905','W906']:
    obsolete=b.FindFootprintByReference(ref);b.Remove(obsolete);keep.append(obsolete)
for p in b.FindFootprintByReference('U2').Pads():
    if p.GetNumber() in ('3','4'):
        p.SetNet(netinfo('PACK_SDA' if p.GetNumber()=='3' else 'PACK_SCL'));p.SetPinType('bidirectional')
r26=b.FindFootprintByReference('R26');r26.SetValue('3.40k');r26.SetField('MPN','CRCW06033K40FKEA')
overlay=k.LoadBoard(str(r7/'electrical/LAB-40-host-contact-placement-only-r7.kicad_pcb'));keep.append(overlay)
locations={'R901':(51.125,146),'R915':(53.375,147.625),'R916':(54.25,144.75),'D915':(45.125,145)}
for ref,(x,y) in {'C404':(52,6.65),'C418':(52.7,10.925),'R15':(3.,8.5)}.items():
    b.FindFootprintByReference(ref).SetPosition(k.VECTOR2I(k.FromMM(141-x),k.FromMM(28.235+y)))
# Replace the wired cover's rear component exclusions with the cartridge base footprint.
for z in list(b.Zones()):
    if z.GetZoneName().startswith('Shell cell bed'):b.Remove(z);keep.append(z)
# Rectangular tiles cover the battery mating area, leaving room only for the two posts and six springs.
xmin,xmax,ymin,ymax=69.3,132.7,74.,172.
openings=[(97.6,104.4,75.4,82.2),(97.6,104.4,165.,171.8),(91.4,110.6,159.4,165.0)]
xs=sorted({xmin,xmax,*[v[i] for v in openings for i in [0,1]]});ys=sorted({ymin,ymax,*[v[i] for v in openings for i in [2,3]]})
for ii,(x,X) in enumerate(zip(xs,xs[1:])):
    for jj,(y,Y) in enumerate(zip(ys,ys[1:])):
        if any(a<(x+X)/2<b0 and c<(y+Y)/2<d for a,b0,c,d in openings):continue
        z=k.ZONE(b);z.SetZoneName(f'Cartridge base keepout {ii}.{jj}');z.SetLayer(k.B_Cu);z.SetIsRuleArea(True);z.SetDoNotAllowFootprints(True)
        z.SetDoNotAllowPads(False);z.SetDoNotAllowTracks(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowZoneFills(False)
        poly=z.Outline();poly.NewOutline()
        for u,v in [(x,y),(X,y),(X,Y),(x,Y)]:poly.Append(k.VECTOR2I(k.FromMM(u),k.FromMM(v)))
        b.Add(z);keep.append(z)

for spec in parts:
    ref=spec['ref']
    if ref.startswith('H'):continue
    src=overlay.FindFootprintByReference(ref) if ref.startswith('J') else b.FindFootprintByReference('D22' if ref=='D915' else 'R26')
    f=k.FOOTPRINT(src);keep.append(f);b.Add(f)
    f.SetUuid(k.KIID(uid('foot '+ref)))
    for i,item in enumerate([*f.Pads(),*f.GraphicalItems(),*f.GetFields()]):item.SetUuid(k.KIID(uid(ref+' item '+str(i))))
    if ref in locations:
        x,y=locations[ref];f.SetPosition(k.VECTOR2I(k.FromMM(141-x),k.FromMM(28.235+y)))
    f.SetReference(ref);f.SetValue(spec['value']);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetField('MPN',spec['mpn']);f.GetField('MPN').SetVisible(False)
    path=spec['datasheet'];path=path if path.startswith('$') else '${KIPRJMOD}/../datasheets/'+path
    f.SetField('Datasheet',path);f.GetField('Datasheet').SetVisible(False)
    f.SetPath(k.KIID_PATH('/'+sheetpath+'/'+partuid(ref)));f.SetSheetfile(sheet);f.SetSheetname('Six-contact battery cartridge')
    pmap={row[0]:row for row in pins[ref]}
    for p in f.Pads():
        if p.GetNumber() in pmap:
            _,pin,typ,net=pmap[p.GetNumber()];p.SetNet(netinfo(net));p.SetPinFunction(pin);p.SetPinType(typ)
tb=b.GetTitleBlock();tb.SetTitle('4-inch Pocket / common M2 mounting posts');tb.SetRevision('R3 / placement');b.SetTitleBlock(tb)
k.SaveBoard(str(dest/(stem+'.kicad_pcb')),b)
