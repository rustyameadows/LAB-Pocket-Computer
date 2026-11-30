"""Build the unrouted review PCB from the locked four-inch board. Run with KiCad Python."""
import json, sys, re, tempfile
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
repo,out=map(lambda s:Path(s).resolve(),sys.argv[1:3])
locked=next((repo/'hardware/rev-4/locked-40-r1/40').glob('*.kicad_pcb')).read_text()
# KiCad emits a single leading tab for top-level objects; retain rule-area zones.
items=re.split(r'(?=^\t\(|^\))',locked,flags=re.M)
def keep(item):
 return not item.startswith(('\t(segment','\t(via','\t(arc')) and (not item.startswith('\t(zone') or ('(keepout' in item and '(name "microSD removal path")' not in item))
with tempfile.NamedTemporaryFile(suffix='.kicad_pcb',mode='w') as tmp:
 tmp.write(''.join(i for i in items if keep(i)));tmp.flush()
 board=k.LoadBoard(tmp.name)
mm=k.ToMM
def vec(x,y): return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def native(x,y):return vec(141-x,28.235+y)
def rear(p):return [round(141-mm(p.x),4),round(mm(p.y)-28.235,4)]
def place(ref,x,y,angle=None):
 f=board.FindFootprintByReference(ref)
 if angle is not None:f.SetOrientationDegrees(angle)
 f.SetPosition(native(x,y))
persistent=[]
def new_fp(ref,lib,name,side,pos,angle,remap,value):
 old=board.FindFootprintByReference(ref)
 signals={p.GetNumber():p.GetNet() for p in old.Pads()}
 new=k.FootprintLoad(str(lib),name)
 persistent.append((old,new,signals))
 board.Remove(old);board.Add(new)
 new.SetFPID(k.LIB_ID('LAB-study-r1' if ref=='J4' else 'Connector_Card',name))
 if side=='rear':new.Flip(k.VECTOR2I(0,0),k.FLIP_DIRECTION_LEFT_RIGHT)
 new.SetReference(ref);new.SetValue(value);new.SetPosition(native(*pos))
 if angle is not None:new.SetOrientationDegrees(angle)
 for p in new.Pads():
  n=p.GetNumber()
  if n in remap:p.SetNet(signals[remap[n]])

place('J801',3.30,59.265,-90);place('J802',76.70,59.265,90)
place('LS2',42.8,24.4);place('LS1',63.3,24.4);place('J5',78.5,36.75);place('MK2',3.2,15.865);place('LED12',2.80,28.30)
new_fp('J4',out/'layout/LAB-study-r1.pretty','Xunpu_SD-102-study-r1','rear',(18.40,4.65),None,
 {'1':'2','2':'3','3':'6','4':'4','5':'5','6':'6','7':'7','8':'8','9':'1','11':'9','SH':'SH'},'SD-102 / C266602')
new_fp('J3','/usr/share/kicad/footprints/Connector_Card.pretty','microSD_HC_Molex_104031-0811','front',(66.,58.5),90,
 {str(i):str(i) for i in range(1,11)}|{'SH':'SH'},'104031-0811 / C585350')
adjust=out/'source/support-positions-r1.json'
if adjust.exists():
 for ref,p in json.loads(adjust.read_text()).items():place(ref,*p)
# Move the old bare-board connector legends to their corresponding new mouths.
for label in board.GetDrawings():
 if not isinstance(label,k.PCB_TEXT): continue
 text=label.GetText();x,y=rear(label.GetPosition())
 if text in ('A','B','G','3V3') and y<12:
  left=x<40
  if text in ('A','B'): u,v=(3.3 if left else 76.7),50.9
  elif text=='G': u,v=(6.15,51.95) if left else (73.85,66.65)
  else: u,v=(5.35,66.95) if left else (74.65,51.65)
  label.SetPosition(native(u,v));label.SetTextSize(vec(.65,.65));label.SetTextThickness(k.FromMM(.12))
 if text=='INT':
  label.SetLayer(k.F_Fab);label.SetText('INT microSD');label.SetMirrored(False);label.SetPosition(native(65,67))
 if text=='EXT':
  label.SetText('SD');label.SetPosition(native(18.4,2.0));label.SetLayer(k.B_Fab)
def reserve(name,layer,x0,y0,x1,y1):
 z=k.ZONE(board);z.SetZoneName(name);z.SetIsRuleArea(True);z.SetLayer(layer)
 z.SetDoNotAllowFootprints(True)
 for attr in ['SetDoNotAllowTracks','SetDoNotAllowVias','SetDoNotAllowPads','SetDoNotAllowZoneFills']:
  if hasattr(z,attr):getattr(z,attr)(False)
 poly=z.Outline();poly.NewOutline()
 for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:poly.Append(native(x,y))
 board.Add(z)
reserve('J4 full-size SD straight entry',k.B_Cu,6.40,-32,30.40,4.35)
reserve('J3 service card entry before display bond',k.F_Cu,72.60,52.85,80,64.15)
reserve('J801 left expansion harness',k.B_Cu,-15,52.515,-.03,66.015)
reserve('J802 right expansion harness',k.B_Cu,80.03,52.515,95,66.015)
rows={}
for f in board.GetFootprints():
 ref=f.GetReference();side='rear' if f.IsFlipped() else 'front';g=f.GetCourtyard(k.B_CrtYd if side=='rear' else k.F_CrtYd)
 if g.OutlineCount(): pol=[rear(p) for p in g.Outline(0).CPoints()]
 else:
  b=f.GetBoundingBox(False,False);x1,y1=rear(b.GetPosition());x2,y2=rear(b.GetEnd());pol=[[x1,y1],[x2,y1],[x2,y2],[x1,y2]]
 rows[ref]=dict(side=side,xy=rear(f.GetPosition()),angle=f.GetOrientationDegrees(),polygon=pol,
  pads=[dict(n=p.GetNumber(),xy=rear(p.GetPosition()),net=p.GetNetname(),drill=mm(p.GetDrillSize().x),
  size=[mm(p.GetSize().x),mm(p.GetSize().y)],angle=p.GetOrientationDegrees(),attr=int(p.GetAttribute())) for p in f.Pads()])
(out/'validation/placement-data-r1.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
title=board.GetTitleBlock()
title.SetTitle('LAB Pocket 4-inch / side expansion and SD cartridge')
title.SetRevision('Placement study R1 - unrouted')
title.SetComment(0,'Mechanical and connector review only')
board.SetTitleBlock(title)
board.SetFileName(str(out/'layout/LAB-40-side-SD-placement-r1.kicad_pcb'))
k.SaveBoard(board.GetFileName(),board)
# Use the released host design rules, not the KiCad defaults for a fresh filename.
import shutil
baseline=repo/'hardware/rev-4/locked-40-r1/40'
project=json.loads(next(baseline.glob('*.kicad_pro')).read_text())
stem=Path(board.GetFileName()).stem
project['meta']['filename']=stem+'.kicad_pro'
(out/'layout'/f'{stem}.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
shutil.copyfile(next(baseline.glob('*.kicad_dru')),out/'layout'/f'{stem}.kicad_dru')

