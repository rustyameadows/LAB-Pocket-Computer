"""Build the host footprint, audit its actual neighborhoods and publish the mechanical interface table.
Coordinates cx/h are measured viewing the keypad, from the bottom-edge midpoint.
"""
import json
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
release=root.parents[1]/'rev-4/locked-40-r1/40'
b=k.LoadBoard(str(next(release.glob('*.kicad_pcb'))))
fps={f.GetReference():f for f in b.GetFootprints()}
cx=k.ToMM(fps['SW18'].GetPosition().x)
edge=192.
rows=[]
for pin,ref,net,dx,width,tip in [(1,'SW17','GND',0,5.90,5.35),(2,'SW18','DOCK_DM',-2.55,4.25,4.45),
                                 (3,'SW18','DOCK_DP',2.55,4.25,4.45),(4,'SW19','DOCK_5V',0,5.90,3.55)]:
    center=k.ToMM(fps[ref].GetPosition().x)+dx
    height=2.75 if net in ("DOCK_DM","DOCK_DP") else 4.5
    h=2.75+height/2
    y=edge-h
    bbox=k.BOX2I(k.VECTOR2I(k.FromMM(center-width/2-.20),k.FromMM(y-height/2-.20)),
                  k.VECTOR2I(k.FromMM(width+.40),k.FromMM(height+.40)))
    hits=[{'net':obj.GetNetname(),'type':'via' if obj.Type()==k.PCB_VIA_T else 'trace','uuid':obj.m_Uuid.AsString()}
          for obj in b.GetTracks() if (obj.Type()==k.PCB_VIA_T or obj.GetLayer()==k.F_Cu) and obj.HitTest(bbox,False,0)]
    occupants=sorted({f.GetReference() for f in fps.values() for p in f.Pads() if p.IsOnLayer(k.F_Cu) and p.GetBoundingBox().Intersects(bbox)})
    assert not occupants,(net,occupants)
    rows.append(dict(pin=pin,key=ref,net=net,x=round(center-cx,3),h=h,width=width,height=height,r=.25,
                     tip=tip,first_contact_lift_mm=round(tip-2.75,3),existing_outer_layer_hits=hits))
assert rows[0]['first_contact_lift_mm']>rows[1]['first_contact_lift_mm']==rows[2]['first_contact_lift_mm']>rows[3]['first_contact_lift_mm']
def fp(name,detail,pads,attr):
    return f'(footprint "{name}" (version 20241229) (generator pcbnew) (layer "F.Cu") (descr "{detail}") (attr {attr})\n'+ '\n'.join(pads)+'\n)\n'
lib=root/'electrical/LAB-Dock-v4.pretty'
lands=[f'  (pad "{v["pin"]}" smd roundrect (at {v["x"]} {-v["h"]}) (size {v["width"]} {v["height"]}) (layers "F.Cu" "F.Mask") (roundrect_rratio {0.25/min(v["height"],v["width"]):.9f}))' for v in rows]
(lib/'Pocket-dock-lands-v4.kicad_mod').write_text(fp('Pocket-dock-lands-v4','Origin on lower board edge at (101,192), orientation zero. Keypad view.',lands,'smd exclude_from_pos_files exclude_from_bom'))
(lib/'Harwin-S1791-42R-upright-v4.kicad_mod').write_text(fp('Harwin-S1791-42R-upright-v4','Recommended 3.00 x 7.50 mm land. Mount with CLOSED BEND toward top edge / decreasing Y.',[
' (fp_rect (start -1.6 -3.85) (end 1.6 3.85) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
' (fp_line (start -1.35 -3.95) (end 1.35 -3.95) (stroke (width 0.15) (type default)) (layer "F.SilkS"))',
' (pad "1" smd rect (at 0 0) (size 3 7.5) (layers "F.Cu" "F.Paste" "F.Mask"))'],'smd'))
harness=[f' (pad "{p}" smd roundrect (at {x} 0) (size 1.1 2.65) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12))' for p,x in enumerate([2.4,.8,-.8,-2.4],1)]
(lib/'Dock-twisted-pair-tail-v4.kicad_mod').write_text(fp('Dock-twisted-pair-tail-v4','Hand solder cable harness; pins 1..4 GND DM DP VBUS.',harness,'smd exclude_from_bom exclude_from_pos_files'))
for name in ['Pocket-dock-lands-v4','Harwin-S1791-42R-upright-v4','Dock-twisted-pair-tail-v4']:
    assert k.FootprintLoad(str(lib),name)
(root/'validation/interface-v4.json').write_text(json.dumps({'host_origin':[cx,edge],'contacts':rows,
 'margin_after_lateral_budget_mm':round((4.25-2.55)/2-(.4+.2+.15),3),
 'data_copper_gap_mm':.85,'sequence_interval_nominal_mm':.9},indent=2)+'\n')
print([(v['pin'],v['net'],v['x'],sorted({a['net'] for a in v['existing_outer_layer_hits']})) for v in rows])
