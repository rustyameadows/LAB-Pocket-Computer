"""Read-only measurement of the release, and nominal V2 contact footprint export."""
from pathlib import Path
import json
import pcbnew as k
k.SwigPyIterator.next = k.SwigPyIterator.__next__

study=Path(__file__).resolve().parents[1]
board_path=next((study.parents[1]/'rev-4/locked-40-r1/40').glob('*.kicad_pcb'))
board=k.LoadBoard(str(board_path))
fps={f.GetReference():f for f in board.GetFootprints()}
cx,bottom=101,192
def bounds(box):
    return [k.ToMM(v) for v in (box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom())]
def nativebox(x0,y0,x1,y1):
    return k.BOX2I(k.VECTOR2I(k.FromMM(x0),k.FromMM(y0)),k.VECTOR2I(k.FromMM(x1-x0),k.FromMM(y1-y0)))
targets=[]
for ref,name in [('SW17','GND'),('SW19','DOCK_5V')]:
    fp=fps[ref]
    land_boxes=[bounds(p.GetBoundingBox()) for p in fp.Pads()]
    left=min(b[0] for b in land_boxes);right=max(b[2] for b in land_boxes)
    x=(left+right)/2
    radius=k.ToMM(next(iter(fp.Pads())).GetRoundRectCornerRadius())
    # Candidate 5.90 x 4.50 mm, both on exactly the same baseline.
    y=187
    box=nativebox(left-.2,y-2.25-.2,right+.2,y+2.25+.2)
    hits=[{'net':t.GetNetname(),'type':'via' if t.Type()==k.PCB_VIA_T else 'trace','id':t.m_Uuid.AsString()} for t in board.GetTracks()
          if (t.Type()==k.PCB_VIA_T or t.GetLayer()==k.F_Cu) and t.HitTest(box,False,0)]
    pads=[f.GetReference() for f in fps.values() for p in f.Pads() if p.IsOnLayer(k.F_Cu) and p.GetBoundingBox().Intersects(box)]
    targets.append(dict(key=ref,net=name,x=x-cx,h=bottom-y,x_edges=[left-cx,right-cx],w=round(right-left,3),height=4.5,r=radius,copper_hits=hits,existing_pads=pads))
rear=[]
for ref,fp in fps.items():
    if fp.GetLayer()!=k.B_Cu:continue
    x0,y0,x1,y1=bounds(fp.GetBoundingBox(False,False))
    if bottom-y1>61:continue
    # Courtyard XY; conservative populated depth. Shell dominates parts it encloses.
    depth=3.65 if ref=='J1' else 2.5 if ref in ('J3','J4') else 3.0
    if ref in ('H902','J905'):depth=8.5
    package=str(fp.GetFPID().GetLibItemName())
    if ref.startswith(('R','C','L')) and any(code in package for code in ('0201','0402','0603')):depth=1.25
    if ref in ('LED5','LED6','LED7','LED8'):depth=2.1
    rear.append(dict(ref=ref,x0=x0-cx,x1=x1-cx,h0=bottom-y1,h1=bottom-y0,depth=depth))
antenna=next(z for z in board.Zones() if 'Johanson' in z.GetZoneName())
box=bounds(antenna.GetBoundingBox())
audit=dict(targets=targets,rear=rear,antenna_xy=box,pad_to_keepout_mm=round(cx+targets[0]['x_edges'][0]-box[2],3))
(study/'validation/board-interface-v2.json').write_text(json.dumps(audit,indent=2)+'\n')
assert targets[0]['w']==targets[1]['w']==5.9 and abs(targets[0]['x']+targets[1]['x'])<1e-6
lines=['(footprint "LAB-Dock-front-lands-v2" (version 20241229) (generator pcbnew) (layer "F.Cu")',
       '  (descr "Origin at bottom edge on centerline. 1 ground, 2 DOCK_5V. Width matches outer land edges of SW17 and SW19.")',
       '  (attr smd exclude_from_pos_files exclude_from_bom)']
for pin,p in enumerate(targets,1):
    lines.append(f'  (pad "{pin}" smd roundrect (at {p["x"]:.3f} {-p["h"]}) (size {p["w"]} {p["height"]}) (layers "F.Cu" "F.Mask") (roundrect_rratio {p["r"]/p["height"]:.9f}))')
lib=study/'electrical/LAB-Dock-v2.pretty';(lib/'LAB-Dock-front-lands-v2.kicad_mod').write_text('\n'.join(lines+[')'])+'\n')
p=k.FootprintLoad(str(lib),'LAB-Dock-front-lands-v2')
for pad in p.Pads():
    assert abs(k.ToMM(pad.GetRoundRectCornerRadius())-.25)<1e-5 and not pad.IsOnLayer(k.F_Paste)
print([(p['key'],p['x'],p['w'],p['existing_pads'],sorted(set(t['net'] for t in p['copper_hits']))) for p in targets])
