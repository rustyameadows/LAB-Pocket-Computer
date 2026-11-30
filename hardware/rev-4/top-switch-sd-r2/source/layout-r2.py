"""Apply the R2 component and mechanical edits to the embedded R1 placement PCB."""
import json, math, re, sys, tempfile
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
repo,out=map(lambda s:Path(s).resolve(),sys.argv[1:3])
root=repo/'hardware/rev-4'
old=next((root/'side-ports-sd-study-r1/layout').glob('*.kicad_pcb'))
base=root/'locked-40-r1/40'
stem='LAB-40-top-switch-r2'
data=old.read_text()
def discard(s):
 if s.startswith('\t(footprint') and re.search(r'\(property "Reference" "(U701|R70[1-3]|C70[1-4])"',s):return True
 if s.startswith('\t(zone') and re.search(r'\(name "(?:Seeed |Camera flex under|J4 full-size)',s):return True
 return False
with tempfile.NamedTemporaryFile(suffix='.kicad_pcb',mode='w') as tmp:
 tmp.write(''.join(s for s in re.split(r'(?=^\t\(|^\))',data,flags=re.M) if not discard(s)));tmp.flush();b=k.LoadBoard(tmp.name)
keep=[];fs={f.GetReference():f for f in b.GetFootprints()}
def native(x,y):return k.VECTOR2I(k.FromMM(141-x),k.FromMM(28.235+y))
def rear(p):return [round(141-k.ToMM(p.x),5),round(k.ToMM(p.y)-28.235,5)]
def place(ref,x,y,deg=None,side=None):
 f=fs[ref]
 if side and (side=='rear')!=f.IsFlipped():f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
 if deg is not None:f.SetOrientationDegrees(deg)
 f.SetPosition(native(x,y))
# Off-centre slot accommodates the wide terminal during threading. The installed neck stays on x40.
slot_x,slot_y,slot_w,slot_h,corner=43.75,13.,14.5,4.,.80
tangent=slot_y+slot_h/2
mouth=tangent+63.45-(40-tangent)-math.pi*1.5
primary={'J4':[22.,2.75], 'SW21':[65.0,1.82,0],'J5':[77.0,11.4,0],
         'MK1':[75.,5.],'MK2':[5.,5.],'LED12':[3.5,22.265],
         'LS2':[21.,37.30,180],'LS1':[59.,37.30,180],'J501':[40.,mouth+5.70,180]}
for ref,p in primary.items():place(ref,*p)
supportfile=out/'source/support-r2.json'
if supportfile.exists():
 for ref,p in json.loads(supportfile.read_text()).items():place(ref,*p)
# Remove the obsolete horizontal camera documentation and milled slot.
for it in list(b.GetDrawings()):
 if isinstance(it,k.PCB_TEXT):
  if it.GetText() in ('A','B','G','3V3') and it.GetLayer()==k.B_SilkS:it.SetTextSize(k.VECTOR2I(800000,800000))
  if it.GetText()=='SD':it.SetPosition(native(22.,.9))
  continue
 if not isinstance(it,k.PCB_SHAPE):continue
 x,y=rear(it.GetCenter())
 if it.GetLayer()==k.Edge_Cuts and 6.5<x<11.5 and 31<y<48:keep.append(it);b.Remove(it)
 elif it.GetLayer() in (k.F_Fab,k.B_Fab):
  a,c=(rear(p) for p in (it.GetStart(),it.GetEnd()))
  # Original ribbon fabrication lines. Retain the panel, lens and pack geometry.
  if (6.5<=a[0]<=47 and 6.5<=c[0]<=47 and 31<=a[1]<=49 and 31<=c[1]<=49 and
     not (35.5<=a[0]<=44.5 and 35.5<=c[0]<=44.5 and 35.5<=a[1]<=44.5 and 35.5<=c[1]<=44.5)):
   keep.append(it);b.Remove(it)
def edge(a,e,mid=None):
 s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_ARC if mid else k.SHAPE_T_SEGMENT)
 if mid:s.SetArcGeometry(native(*a),native(*mid),native(*e))
 else:s.SetStart(native(*a));s.SetEnd(native(*e))
 s.SetLayer(k.Edge_Cuts);s.SetWidth(k.FromMM(.05));b.Add(s);keep.append(s)
x=slot_x-slot_w/2;X=x+slot_w;y=slot_y-slot_h/2;Y=y+slot_h;r=corner;t=r*(1-math.sqrt(.5))
edge((x+r,y),(X-r,y));edge((X-r,y),(X,y+r),(X-t,y+t));edge((X,y+r),(X,Y-r))
edge((X,Y-r),(X-r,Y),(X-t,Y-t));edge((X-r,Y),(x+r,Y));edge((x+r,Y),(x,Y-r),(x+t,Y-t))
edge((x,Y-r),(x,y+r));edge((x,y+r),(x+r,y),(x+t,y+t))
def zone(name,layer,xy):
 z=k.ZONE(b);z.SetZoneName(name);z.SetLayer(layer);z.SetIsRuleArea(True);z.SetDoNotAllowFootprints(True)
 z.SetDoNotAllowTracks(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowZoneFills(False)
 poly=z.Outline();poly.NewOutline()
 for a in xy:poly.Append(native(*a))
 b.Add(z);keep.append(z)
def rect(name,layer,x,y,X,Y):zone(name,layer,[(x,y),(X,y),(X,Y),(x,Y)])
for layer in (k.F_Cu,k.B_Cu):rect('Camera terminal threading window',layer,x-.20,y-.20,X+.20,Y+.2)
rect('Seated camera flex neck',k.B_Cu,36.75,14.0,43.25,35.5)
rect('Centered optical head',k.B_Cu,35.5,35.5,44.5,44.5)
zone('Vertical camera flex to J501',k.F_Cu,[(36.75,14),(43.25,14),(43.25,mouth-8),(46.5,mouth-5.5),(46.5,mouth-.45),(33.5,mouth-.45),(33.5,mouth-5.5),(36.75,mouth-8)])
rect('J4 user cartridge entry',k.B_Cu,10.,-32,34.,2.45)
# V4's four front contact areas use x in front view and h above the bottom edge.
for target in json.loads((out/'source/dock-contact-datums-r2.json').read_text()):
 x=40-target['x'];y=163.765-target['h'];w=target['width'];h=target['height']
 rect('Reserved dock contact / '+target['net'],k.F_Cu,x-w/2,y-h/2,x+w/2,y+h/2)
for p in fs['U2'].Pads():
 if p.GetNetname() in ('RP_TX_TO_GPS','GPS_TX_TO_RP'):
  name=f"unconnected-(U2-{p.GetPinFunction().split('_')[0]}-Pad{p.GetNumber()})"
  n=k.NETINFO_ITEM(b,name);b.Add(n);keep.append(n);p.SetNet(n);p.SetPinType('bidirectional+no_connect')
# Match socket footprint identity to the hierarchy, including the explicitly unused WP pin.
locked=k.LoadBoard(str(next(base.glob('*.kicad_pcb'))));keep.append(locked)
for ref in ('J3','J4'):
 f=fs[ref]
 for prop,val in [('MPN','SD-102' if ref=='J4' else '104031-0811'),('LCSC','C266602' if ref=='J4' else 'C585350')]:
  f.SetField(prop,val);f.GetField(prop).SetVisible(False)
 f.SetField('Datasheet','${KIPRJMOD}/../references/'+('Xunpu-SD-102-drawing-r1.pdf' if ref=='J4' else 'Molex-104031-0811-drawing-r1.pdf'))
 orig=locked.FindFootprintByReference(ref);f.SetPath(orig.GetPath());f.SetSheetname(orig.GetSheetname());f.SetSheetfile(stem+'-panel-storage.kicad_sch')
 for p in f.Pads():
  if ref=='J4' and p.GetNumber()=='10':
   n=k.NETINFO_ITEM(b,'unconnected-(J4-WP-Pad10)');b.Add(n);keep.append(n);p.SetNet(n);p.SetPinFunction('WP');p.SetPinType('passive+no_connect')
for f in fs.values():f.SetSheetfile(f.GetSheetfile().replace('LAB-40-locked-r1',stem))
tb=b.GetTitleBlock();tb.SetTitle('LAB Pocket 4-inch / top power and vertical camera');tb.SetRevision('R2 placement / unrouted');b.SetTitleBlock(tb)
rows={}
for ref,f in fs.items():
 side='rear' if f.IsFlipped() else 'front';g=f.GetCourtyard(k.B_CrtYd if f.IsFlipped() else k.F_CrtYd)
 if g.OutlineCount():pol=[rear(p) for p in g.Outline(0).CPoints()]
 else:
  bb=f.GetBoundingBox(False,False);a,c=rear(bb.GetPosition());A,C=rear(bb.GetEnd());pol=[[a,c],[A,c],[A,C],[a,C]]
 rows[ref]=dict(side=side,xy=rear(f.GetPosition()),angle=f.GetOrientationDegrees(),polygon=pol,
  pads=[dict(n=p.GetNumber(),xy=rear(p.GetPosition()),net=p.GetNetname(),drill=k.ToMM(p.GetDrillSize().x),size=[k.ToMM(p.GetSize().x),k.ToMM(p.GetSize().y)],angle=p.GetOrientationDegrees()) for p in f.Pads()])
(out/'validation/placement-r2.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
b.SetFileName(str(out/'layout'/f'{stem}.kicad_pcb'));k.SaveBoard(b.GetFileName(),b)
cfg=json.loads((base/'LAB-40-locked-r1.kicad_pro').read_text());cfg['meta']['filename']=stem+'.kicad_pro'
(out/'layout'/f'{stem}.kicad_pro').write_text(json.dumps(cfg,indent=2)+'\n')
(out/'layout'/f'{stem}.kicad_dru').write_bytes(next(base.glob('*.kicad_dru')).read_bytes())
