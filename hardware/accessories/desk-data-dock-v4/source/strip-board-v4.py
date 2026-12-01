"""Four-contact upright PCB. Coordinates are read looking AT the springs (opposite keypad view)."""
from pathlib import Path
import json, math
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
e=root/'electrical';lib=e/'LAB-Dock-v4.pretty'
rows=json.loads((root/'validation/interface-v4.json').read_text())['contacts']
b=k.BOARD();b.SetCopperLayerCount(4);b.GetDesignSettings().SetBoardThickness(k.FromMM(1))
def pos(x,y):return k.VECTOR2I(k.FromMM(x+100),k.FromMM(y+100))
nets={}
for r in rows:
    n=k.NETINFO_ITEM(b,r['net']);b.Add(n);nets[r['net']]=n
def footprint(name,ref,val,x,y,ns):
    f=k.FootprintLoad(str(lib),name);f.SetFPID(k.LIB_ID('LAB-Dock-v4',name));f.SetReference(ref);f.SetValue(val)
    if ref.startswith('J'):
        f.GetField('Datasheet').SetText('${KIPRJMOD}/../../desk-charge-dock-v1/references/Harwin-S1791-42R-drawing-v1.pdf')
    f.SetPosition(pos(x,y));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
    for pad in f.Pads():pad.SetNet(nets[ns[pad.GetNumber()]])
    return f
def line(a,bp,layer,thick):
    s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_SEGMENT);s.SetLayer(layer);s.SetWidth(k.FromMM(thick));s.SetStart(pos(*a));s.SetEnd(pos(*bp));b.Add(s)
# 37 mm wide / 1 mm thick; ears match mechanical-v4 exactly.
outline=[(-18.5,9.4),(-18.5,-7.95)]
for r in sorted(rows,key=lambda v:-v['x']):
    x=-r['x']; top=-r['tip']-6.25
    outline += [(x-2.15,-7.95),(x-2.15,top),(x+2.15,top),(x+2.15,-7.95)]
outline += [(18.5,-7.95),(18.5,9.4)]
for a,c in zip(outline,outline[1:]+outline[:1]):line(a,c,k.Edge_Cuts,.05)
for v in rows:footprint('Harwin-S1791-42R-upright-v4','J'+str(v['pin']),'S1791-42R',-v['x'],-(v['tip']+2),{'1':v['net']})
tail=footprint('Dock-twisted-pair-tail-v4','W1','Four-wire USB tail',0,6.9,{str(v['pin']):v['net'] for v in rows})
def track(net,pts,width):
    dist=0
    for a,c in zip(pts,pts[1:]):
        t=k.PCB_TRACK(b);t.SetStart(pos(*a));t.SetEnd(pos(*c));t.SetWidth(k.FromMM(width));t.SetLayer(k.F_Cu);t.SetNet(nets[net]);b.Add(t);dist+=math.dist(a,c)
    return dist
lengths={}
for v in rows:
    x=-v['x'];sgn=1 if x>0 else -1;y=-(v['tip']+2);net=v['net']
    if v['pin'] in (2,3):
        p=[(x,y),(x,-2.45),(sgn*.21,-.11),(sgn*.21,5.01),(sgn*.8,5.60),(sgn*.8,6.9)]
        lengths[net]=track(net,p,.20)
    else:
        track(net,[(x,y),(x,-1.2),(sgn*8.50,3.8),(sgn*5.5,3.8),(sgn*2.4,6.9)],.85)
def via(x,y):
    v=k.PCB_VIA(b);v.SetPosition(pos(x,y));v.SetWidth(k.FromMM(.60));v.SetDrill(k.FromMM(.3));v.SetNet(nets['GND']);b.Add(v)
# Ground on L2. Vias connect it to both ends of the actual ground conductor.
for x,y in [(13.5,-1.70),(2.4,5.9)]:
    via(x,y)
# Second via is connected by a short spur to the ground tail.
track('GND',[(2.4,5.9),(2.4,6.9)],.45)
zone=k.ZONE(b);zone.SetLayer(k.In1_Cu);zone.SetNet(nets['GND']);zone.SetLocalClearance(k.FromMM(.20))
zone.Outline().NewOutline()
for x,y in [(-19,-13),(19,-13),(19,10),(-19,10)]:zone.Outline().Append(pos(x,y))
b.Add(zone)
k.ZONE_FILLER(b).Fill(b.Zones())
assert abs(lengths['DOCK_DP']-lengths['DOCK_DM'])<1e-6
k.SaveBoard(str(e/'LAB-dock-contact-strip-v4.kicad_pcb'),b)
(e/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "LAB-Dock-v4")(type "KiCad")(uri "${KIPRJMOD}/LAB-Dock-v4.pretty")(options "")(descr "")))\n')
(root/'validation/strip-route-v4.json').write_text(json.dumps({'signal_centerlines_mm':lengths,'pair_gap_coupled_region_mm':.22,'trace_width_mm':.20,'inner_reference':'L2 GND','impedance_target_ohm':90,'stackup_and_channel_pending_fabricator_and_measurement':True},indent=2)+'\n')
