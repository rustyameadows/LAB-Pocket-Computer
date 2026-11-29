"""Build placement and export Specctra input, or import the checked R1 routing session."""
import json,sys,subprocess,xml.etree.ElementTree as ET,runpy
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
globals().update(runpy.run_path(str(Path(__file__).with_name('design-r1.py'))))
scratch=Path(sys.argv[1]).resolve();scratch.mkdir(exist_ok=True,parents=True)
library=ec/'Deck-r1.pretty'; repo=root.parents[2]
baseline=repo/'hardware/rev-4/locked-40-r1/40/LAB-40-locked-r1.kicad_pcb'
locked=k.LoadBoard(str(baseline));pcb=k.BOARD();pcb.SetCopperLayerCount(2);pcb.GetDesignSettings().SetBoardThickness(k.FromMM(1.6))
def at(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def boxline(a,b,layer,w):
 s=k.PCB_SHAPE(pcb);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(at(*a));s.SetEnd(at(*b));s.SetLayer(layer);s.SetWidth(k.FromMM(w));pcb.Add(s)
# Through pins with the supplied header insulator between the two boards give the
# QT Py's bottom components air. Number pins from the module component side.
lines=['(footprint "QT-Py-4900-r1" (version 20241229)(generator pcbnew)(layer "F.Cu")(attr through_hole)',
 '(fp_rect (start -9.2 -10.6)(end 9.2 10.7)(stroke (width .05)(type default))(fill none)(layer "F.CrtYd"))',
 '(fp_rect (start -8.89 -10.3505)(end 8.89 10.3505)(stroke (width .15)(type default))(fill none)(layer "F.Fab"))']
for x,pins in [(-7.62,[f'D{i}' for i in range(7)]),(7.62,['5V','G','3V','D10','D9','D8','D7'])]:
 for i,n in enumerate(pins):
  y=(i-3)*2.54
  lines.append(f'(pad "{n}" thru_hole {"rect" if n=="D0" else "circle"} (at {x} {y:.3f})(size 1.72 1.72)(drill 1)(layers "*.Cu" "*.Mask"))')
for x in (-7.62,7.62):
 lines.append(f'(model "${{KICAD10_3DMODEL_DIR}}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x07_P2.54mm_Vertical.step" (offset (xyz {x} 7.62 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0)))')
lines.append('(model "${KIPRJMOD}/../references/Adafruit-QT-Py-RP2040-r1.step" (offset (xyz -8.89 -10.3505 2.54))(scale (xyz 1 1 1))(rotate (xyz 0 0 0))))')
(library/'QT-Py-4900-r1.kicad_mod').write_text('\n'.join(lines)+'\n')
project=ec/(name+'.kicad_pro'); template=repo/'hardware/accessories/desk-data-dock-v4/electrical/LAB-dock-contact-strip-v4.kicad_pro'
cfg=json.loads(template.read_text());cfg['meta']['filename']=project.name
std=cfg['net_settings']['classes'][0];std.update(clearance=.16,track_width=.23,via_diameter=.65,via_drill=.30)
supply=dict(std,name='Supply',priority=1,track_width=.45,clearance=.16)
cfg['net_settings']['classes']=[std,supply]
cfg['net_settings']['netclass_patterns']=[{'netclass':'Supply','pattern':net} for net in ('SYS5','GND','DOCK_5V')]
cfg['board']['design_settings']['rules'].update(min_clearance=.15,min_track_width=.18,min_via_diameter=.60,min_through_hole_diameter=.3,min_copper_edge_clearance=.3,min_hole_clearance=.20)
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
for a,b in [((65.035,32.27),(91.97,32.27)),((94.79,32.27),(107.21,32.27)),((110.03,32.27),(136.965,32.27)),((136.965,32.27),(136.965,104.2)),((136.965,104.2),(65.035,104.2)),((65.035,104.2),(65.035,40.90)),((65.035,38.1),(65.035,32.27))]:
 boxline(a,b,k.F_SilkS,.16)
def addtext(text,x,y,layer,h):
 t=k.PCB_TEXT(pcb);t.SetText(text);t.SetLayer(layer);t.SetPosition(at(x,y));t.SetTextSize(at(h,h));t.SetTextThickness(k.FromMM(.16));t.SetMirrored(layer==k.B_SilkS);pcb.Add(t)
addtext('LAB  /  KEY DECK R1',101,112,k.B_SilkS,1.6)
addtext('USB-C',101,52,k.B_SilkS,1)
for p in parts:
 libname,fpname=p.fp.split(':')
 folder=library if libname=='Deck-r1' else Path('/usr/share/kicad/footprints')/(libname+'.pretty')
 f=k.FootprintLoad(str(folder),fpname)
 assert f,p.fp
 f.SetFPID(k.LIB_ID(libname,fpname));f.SetReference(p.ref);f.SetValue(p.value)
 c=nodes[p.ref];f.GetField('Datasheet').SetText(c.findtext('datasheet') or '')
 path=c.find('sheetpath').get('tstamps').rstrip('/')+'/'+c.findtext('tstamps')
 f.SetPath(k.KIID_PATH(path));f.SetPosition(at(*p.xy))
 pcb.Add(f)
 if p.back:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(p.angle if not p.back or p.kind=="EdgeRGB" else p.angle+180)
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for pad in f.Pads():
  if pad.GetNumber():
   net=links.get((p.ref,pad.GetNumber()))
   if net:pad.SetNet(net)
# Restrict via holes in the dock's wipe area on both faces; covered traces can pass.
keep=k.ZONE(pcb);keep.SetIsRuleArea(True);keep.SetLayerSet(k.LSET.AllCuMask(2));keep.SetDoNotAllowVias(True);keep.SetDoNotAllowTracks(False);keep.SetDoNotAllowZoneFills(False);keep.SetDoNotAllowPads(False);keep.SetDoNotAllowFootprints(False)
keep.SetZoneName('Dock contact wipe');keep.Outline().NewOutline()
for xy in [(62,181),(140,181),(140,191.9),(62,191.9)]:keep.Outline().Append(at(*xy))
pcb.Add(keep)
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
