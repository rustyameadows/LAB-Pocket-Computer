"""Check four conductive strike sites plus 0.09 mm XY allowance in native KiCad."""
from pathlib import Path
import json,math
import pcbnew as k
if not hasattr(k.SwigPyIterator,'next'):k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parent
board=k.LoadBoard(str(next((root.parents[1]/'electrical/40').glob('*.kicad_pcb'))))
setups=json.loads((root/'checks/nominal-fit-r1.json').read_text())['locations']
findings=[]
for item in setups:
    x,y=item['strike_kicad']
    rect=k.BOX2I(k.VECTOR2I(k.FromMM(x-1.09),k.FromMM(y-3.09)),k.VECTOR2I(k.FromMM(2.18),k.FromMM(6.18)))
    clashes=[]
    for fp in board.GetFootprints():
        if fp.GetLayer()==k.F_Cu and fp.GetBoundingBox(False,False).Intersects(rect):
            clashes.append(fp.GetReference())
        for pad in fp.Pads():
            if (pad.GetDrillSize().x or pad.IsOnLayer(k.F_Cu)) and pad.GetBoundingBox().Intersects(rect):
                clashes.append(fp.GetReference()+' pad '+pad.GetNumber())
    for track in board.GetTracks():
        if isinstance(track,k.PCB_VIA) and track.GetBoundingBox().Intersects(rect):clashes.append('via')
    for zone in board.Zones():
        if zone.GetIsRuleArea() and zone.GetBoundingBox().Intersects(rect):clashes.append(zone.GetZoneName())
    edge=board.GetBoardEdgesBoundingBox()
    assert edge.Contains(rect)
    for drawing in board.GetDrawings():
        if drawing.GetLayer()==k.Edge_Cuts and drawing.HitTest(rect,False,0):clashes.append('edge cut')
    findings.append({'center_kicad_mm':[x,y],'footprint_pad_drill_keepout_edge_intersections':clashes})
assert not any(p['footprint_pad_drill_keepout_edge_intersections'] for p in findings),findings
(root/'checks/board-sites-r1.json').write_text(json.dumps(findings,indent=2)+'\n')
