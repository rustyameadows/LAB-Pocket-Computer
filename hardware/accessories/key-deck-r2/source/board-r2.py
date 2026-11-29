"""Build placement and export Specctra input, or import the checked R1 routing session."""
import json,sys,subprocess,xml.etree.ElementTree as ET,runpy
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
globals().update(runpy.run_path(str(Path(__file__).with_name('design-r2.py'))))
scratch=Path(sys.argv[1]).resolve();scratch.mkdir(exist_ok=True,parents=True)
library=ec/'Deck-r2.pretty'; repo=root.parents[2]
baseline=repo/'hardware/rev-4/locked-40-r1/40/LAB-40-locked-r1.kicad_pcb'
locked=k.LoadBoard(str(baseline));pcb=k.BOARD();pcb.SetCopperLayerCount(2);pcb.GetDesignSettings().SetBoardThickness(k.FromMM(1.6))
def at(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def boxline(a,b,layer,w):
 s=k.PCB_SHAPE(pcb);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(at(*a));s.SetEnd(at(*b));s.SetLayer(layer);s.SetWidth(k.FromMM(w));pcb.Add(s)
project=ec/(name+'.kicad_pro'); template=repo/'hardware/accessories/desk-data-dock-v4/electrical/LAB-dock-contact-strip-v4.kicad_pro'
cfg=json.loads(template.read_text());cfg['meta']['filename']=project.name
std=cfg['net_settings']['classes'][0];std.update(clearance=.15,track_width=.18,via_diameter=.65,via_drill=.30)
supply=dict(std,name='Supply',priority=1,track_width=.45,clearance=.15)
cfg['net_settings']['classes']=[std,supply]
cfg['net_settings']['netclass_patterns']=[{'netclass':'Supply','pattern':net} for net in ('SYS5','GND','DOCK_5V')]
cfg['board']['design_settings']['rules'].update(min_clearance=.15,min_track_width=.15,min_via_diameter=.60,min_through_hole_diameter=.3,min_copper_edge_clearance=.3,min_hole_clearance=.20)
def rules():project.write_text(json.dumps(cfg,indent=2)+'\n')
rules()
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(scratch/'deck.xml'),str(ec/(name+'.kicad_sch'))],check=True)
xml=ET.parse(scratch/'deck.xml');netmap={};links={}
for n in xml.findall('./nets/net'):
 net=k.NETINFO_ITEM(pcb,n.get('name'));pcb.Add(net);netmap[n.get('name')]=net
 for p in n.findall('node'):links[(p.get('ref'),p.get('pin'))]=net
nodes={c.get('ref'):c for c in xml.findall('./components/comp')}
for s in locked.GetDrawings():
 if s.GetLayer()==k.Edge_Cuts or (isinstance(s,k.PCB_TEXT) and s.GetLayer()==k.F_SilkS and s.GetText() in [f'{i:02d}' for i in range(1,21)]):
  pcb.Add(s.Duplicate())
# Mark the exact visible glass area. The top line breaks beside header solder joints.
for a,b in [((65.035,32.27),(136.965,32.27)),((136.965,32.27),(136.965,104.2)),((136.965,104.2),(65.035,104.2)),((65.035,104.2),(65.035,40.90)),((65.035,38.1),(65.035,32.27))]:
 boxline(a,b,k.F_SilkS,.16)
def addtext(text,x,y,layer,h):
 t=k.PCB_TEXT(pcb);t.SetText(text);t.SetLayer(layer);t.SetPosition(at(x,y));t.SetTextSize(at(h,h));t.SetTextThickness(k.FromMM(.16));t.SetMirrored(layer==k.B_SilkS);pcb.Add(t)
addtext('LAB  /  KEY DECK R2',101,112,k.B_SilkS,1.6)
addtext('BOOT',124,104.7,k.B_SilkS,1)
for p in parts:
 libname,fpname=p.fp.split(':')
 folder=library if libname=='Deck-r2' else Path('/usr/share/kicad/footprints')/(libname+'.pretty')
 f=k.FootprintLoad(str(folder),fpname)
 assert f,p.fp
 f.SetFPID(k.LIB_ID(libname,fpname));f.SetReference(p.ref);f.SetValue(p.value)
 c=nodes[p.ref];f.GetField('Datasheet').SetText(c.findtext('datasheet') or '')
 path=c.find('sheetpath').get('tstamps').rstrip('/')+'/'+c.findtext('tstamps')
 f.SetPath(k.KIID_PATH(path));f.SetPosition(at(*p.xy))
 pcb.Add(f)
 if p.back:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(p.angle if not p.back or p.kind=="EdgeRGB" else p.angle+180)
 if p.ref in core_map:
  best=None
  for angle in (0,90,180,270):
   f.SetOrientationDegrees(angle)
   errors=[]
   for pad in f.Pads():
    n=pad.GetNumber()
    if not n or n=='57':continue
    orig=core_map[p.ref]['pads'][n][3]
    target=at(*transform(orig));errors.append((pad.GetPosition()-target).EuclideanNorm())
   score=sum(errors)
   if best is None or score<best[0]:best=(score,angle)
  f.SetOrientationDegrees(best[1])
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for pad in f.Pads():
  if pad.GetNumber():
   net=links.get((p.ref,pad.GetNumber()))
   if net:pad.SetNet(net)
# Restrict via holes in the dock's wipe area on both faces; covered traces can pass.
keep=k.ZONE(pcb);keep.SetIsRuleArea(True);keep.SetLayerSet(k.LSET.AllCuMask(2));keep.SetDoNotAllowVias(True);keep.SetDoNotAllowTracks(False);keep.SetDoNotAllowZoneFills(False);keep.SetDoNotAllowPads(False);keep.SetDoNotAllowFootprints(False)
keep.SetZoneName('Dock contact wipe');keep.Outline().NewOutline()
for xy in [(83,184),(92,184),(92,190),(83,190)]:keep.Outline().Append(at(*xy))
pcb.Add(keep)
right=k.Cast_to_ZONE(keep.Duplicate(False))
right.Move(at(27,0))
right.SetZoneName('Positive dock contact wipe')
pcb.Add(right)
# Preserve the Raspberry Pi two-layer reference clock and flash escape routing.
# Relative coordinates are reflected onto the rear face together with their components.
for raw,side,start,end,width,drill in json.loads((root/'source/pi-short-tracks-r2.json').read_text()):
 net=netmap[signal(raw)]
 if drill:
  t=k.PCB_VIA(pcb);t.SetPosition(at(*transform(start)));t.SetDrill(k.FromMM(drill))
 else:
  t=k.PCB_TRACK(pcb);t.SetStart(at(*transform(start)));t.SetEnd(at(*transform(end)));t.SetLayer(k.B_Cu if side=='F.Cu' else k.F_Cu)
 t.SetNet(net);t.SetWidth(k.FromMM(width));t.SetLocked(True);pcb.Add(t)
board=ec/(name+'.kicad_pcb')
if len(sys.argv)>2:
 assert k.ImportSpecctraSES(pcb,str(Path(sys.argv[2]).resolve()))
 for layer in (k.F_Cu,k.B_Cu):
  z=k.ZONE(pcb);z.SetLayer(layer);z.SetNet(netmap['GND']);z.SetLocalClearance(k.FromMM(.20));z.SetMinThickness(k.FromMM(.20));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
  z.Outline().NewOutline()
  for xy in [(60,27),(142,27),(142,193),(60,193)]:z.Outline().Append(at(*xy))
  pcb.Add(z)
 k.ZONE_FILLER(pcb).Fill(pcb.Zones());k.SaveBoard(str(board),pcb);rules()
else:
 k.SaveBoard(str(board),pcb);rules()
 pcb=k.LoadBoard(str(board));assert k.ExportSpecctraDSN(pcb,str(scratch/'deck.dsn'))
