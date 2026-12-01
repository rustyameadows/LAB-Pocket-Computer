"""Place the 28 x 16 mm rear board and route the USB pair before general routing.

Usage with system KiCad Python: entry-board-v4.py <scratch> [completed.ses]
Export the DSN once, run Freerouting with L2 reserved, then import the SES.
"""
from pathlib import Path
import json,sys,subprocess,math,xml.etree.ElementTree as ET
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]; ecad=root/'electrical'
scratch=Path(sys.argv[1]).resolve();scratch.mkdir(exist_ok=True,parents=True)
name='LAB-dock-usb-entry-v4'
project=ecad/(name+'.kicad_pro')
cfg=json.loads((ecad/'LAB-dock-contact-strip-v4.kicad_pro').read_text())
cfg['meta']['filename']=project.name
rules=cfg['board']['design_settings']['rules']
rules.update(min_clearance=.1,min_track_width=.15,min_via_diameter=.45,min_through_hole_diameter=.2,min_hole_clearance=.2,min_copper_edge_clearance=.3)
default=cfg['net_settings']['classes'][0];default.update(clearance=.13,track_width=.16,via_diameter=.5,via_drill=.25,diff_pair_width=.20,diff_pair_gap=.22)
def save_rules():
    project.write_text(json.dumps(cfg,indent=2)+'\n')
save_rules()
xml=scratch/(name+'.xml')
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(ecad/(name+'.kicad_sch'))],check=True)
netlist=ET.parse(xml)
b=k.BOARD();b.SetCopperLayerCount(4);b.GetDesignSettings().SetBoardThickness(k.FromMM(1))
def pos(x,y):
    return k.VECTOR2I(k.FromMM(100+x),k.FromMM(100+y))
def track(net,coords,width=.20,layer=k.F_Cu):
    length=0
    for a,z in zip(coords,coords[1:]):
        t=k.PCB_TRACK(b);t.SetStart(pos(*a));t.SetEnd(pos(*z));t.SetWidth(k.FromMM(width));t.SetLayer(layer);t.SetNet(nets[net]);t.SetLocked(True);b.Add(t);length+=math.dist(a,z)
    return length
def via(net,x,y):
    v=k.PCB_VIA(b);v.SetPosition(pos(x,y));v.SetWidth(k.FromMM(.5));v.SetDrill(k.FromMM(.25));v.SetNet(nets[net]);v.SetLocked(True);b.Add(v)
nets={};lookup={}
for n in netlist.findall('./nets/net'):
    s=n.get('name');net=k.NETINFO_ITEM(b,s);b.Add(net);nets[s]=net
    for node in n.findall('node'):lookup[node.get('ref'),node.get('pin')]=net
placement={'J1':(0,4.70),'D1':(0,-2.55),'W1':(0,-6.1),
 'U1':(-8.5,-.35),'U2':(-11.8,-4.8),'U3':(7.3,-2.7),'U4':(10.8,4),'Q1':(10.7,-2.4),
 'R1':(-8.5,3.3),'R2':(-12.0,3.3),'R3':(-8.2,-3.3),'R4':(5.3,-5.6),
 'R5':(8.5,-6.0),'R6':(11.8,-6.0),'C1':(-11.5,.2),'C2':(-7.4,-6.1),
 'C3':(4.1,-1.8),'C4':(-4.1,-2.8),'C5':(11.15,.65)}
for c in netlist.findall('./components/comp'):
    ref=c.get('ref');lib,part=c.findtext('footprint').split(':')
    road=ecad/'LAB-Dock-v4.pretty' if lib=='LAB-Dock-v4' else Path('/usr/share/kicad/footprints')/(lib+'.pretty')
    f=k.FootprintLoad(str(road),part);assert f,(ref,part)
    f.SetFPID(k.LIB_ID(lib,part));f.SetReference(ref);f.SetValue(c.findtext('value'))
    f.SetPath(k.KIID_PATH('/'+c.findtext('tstamps')))
    f.GetField('Datasheet').SetText(c.findtext('datasheet') or '')
    f.SetPosition(pos(*placement[ref]));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
    for p in f.Pads():
        if p.GetNumber():p.SetNet(lookup[ref,p.GetNumber()])
# Front of USB shell faces increasing Y (toward rear wall).
outline=[(-14,-8),(14,-8),(14,8),(-14,8)]
for a,z in zip(outline,outline[1:]+outline[:1]):
    line=k.PCB_SHAPE(b);line.SetShape(k.SHAPE_T_SEGMENT);line.SetStart(pos(*a));line.SetEnd(pos(*z));line.SetLayer(k.Edge_Cuts);line.SetWidth(k.FromMM(.05));b.Add(line)
lengths={}
for sign,net,layer in [(-1,'DOCK_DP',k.In2_Cu),(1,'DOCK_DM',k.B_Cu)]:
    def mirror(coords):return [(sign*x,y) for x,y in coords]
    y=1.02
    lengths[net]=track(net,mirror([(.25,y),(.25,.25),(.21,.21),(.21,-1.985),(.35,-2.125),(.72,-2.495),(.72,-3.49),(.21,-4),(.21,-4.61),(.80,-5.20),(.80,-6.1)]))
    track(net,mirror([(.25,y),(.25,1.82),(.45,2.02),(.45,2.25)]),.17)
    track(net,mirror([(-.75,y),(-.75,1.65),(-1.30,2.20),(-1.30,3.60)]),.17)
    for x,yy in mirror([(.45,2.25),(-1.30,3.60)]):via(net,x,yy)
    track(net,mirror([(.45,2.25),(-.90,3.60),(-1.30,3.60)]),.17,layer)
# Escape the grounded clamp and current-limiter pads before routing other signals.
for pad,ev in [((0,-2.975),(0,-3.40)),((7.30,-1.8375),(7.30,-.97))]:
    track('GND',[pad,ev],.18)
    via('GND',*ev)
# Lower inner plane supplies the return directly below the main F.Cu pair.
zone=k.ZONE(b);zone.SetLayer(k.In1_Cu);zone.SetNet(nets['GND']);zone.SetLocalClearance(k.FromMM(.18));zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
zone.Outline().NewOutline()
for point in outline:zone.Outline().Append(pos(*point))
b.Add(zone)
file=ecad/(name+'.kicad_pcb')
if len(sys.argv)>2:
    assert k.ImportSpecctraSES(b,str(Path(sys.argv[2]).resolve()))
    k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(file),b);save_rules()
else:
    k.SaveBoard(str(file),b);save_rules()
    # Load companion design rules from the named project for Specctra export.
    b=k.LoadBoard(str(file));assert k.ExportSpecctraDSN(b,str(scratch/'entry.dsn'))
(root/'validation/entry-pair-v4.json').write_text(json.dumps({'main_pair_mm':lengths,'outline_mm':[28,16],'pcb_thickness_mm':1,'bay_mm':[29,17],'target_differential_impedance_ohm':90,'measured':False},indent=2)+'\n')
