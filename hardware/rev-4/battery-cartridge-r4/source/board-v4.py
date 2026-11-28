"""Clear the four-inch rear pack envelope while preserving the routed charger fanout."""
import json
from pathlib import Path
import pcbnew as k

root = Path(__file__).resolve().parents[1]
previous = root.parent / 'battery-cartridge-r3' / 'electrical'
output = root / 'electrical' / '40'
for src in (previous/'40').iterdir():
    if src.suffix not in ('.kicad_sch','.kicad_sym','.kicad_pro') and src.name not in ('fp-lib-table','sym-lib-table'):
        continue
    content = src.read_text().replace('battery-v3','battery-v4').replace('Battery system V3','Battery system V4').replace('S31 battery V3','S31 battery V4')
    (output/src.name.replace('battery-v3','battery-v4')).write_text(content)
for name in ('datasheets','libraries','LAB-Battery.pretty','LAB-Battery.3dshapes'):
    link = output.parent/name
    if not link.exists():
        link.symlink_to(Path('../../battery-cartridge-r3/electrical')/name,target_is_directory=True)
k.SwigPyIterator.next = k.SwigPyIterator.__next__
src = next((previous/'40').glob('*.kicad_pcb'))
board = k.LoadBoard(str(src))
def point(x,y):
    return k.VECTOR2I(round(x*1e6),round(y*1e6))
moves = json.loads((root/'source/board-moves-v4.json').read_text())
# Translate the charger's fanout as a unit up to the first fixed escape vias.
# The central thermal via and both inner ground connections follow its EP.
shift = point(0,moves['U11'][1]-174.1)
def moves_with_charger(p):
    return 89.20e6 <= p.x <= 93.70e6 and 173.0e6 <= p.y <= 176.31e6
for track in board.GetTracks():
    if isinstance(track,k.PCB_VIA):
        if moves_with_charger(track.GetPosition()):
            track.Move(shift)
    else:
        if moves_with_charger(track.GetStart()):
            track.SetStart(track.GetStart()+shift)
        if moves_with_charger(track.GetEnd()):
            track.SetEnd(track.GetEnd()+shift)
# Give the inner-layer return a separate elbow clear of the charge-rate via.
segment = next(t for t in board.GetTracks() if t.GetLayer()==k.In4_Cu and t.GetNetname()=='GND' and t.GetStart()==point(99.4,176.15))
end = k.VECTOR2I(segment.GetEnd())
elbow = point(94.5,174.45)
segment.SetEnd(elbow)
tail = k.PCB_TRACK(board)
tail.SetStart(elbow); tail.SetEnd(end); tail.SetWidth(segment.GetWidth())
tail.SetNet(segment.GetNet()); tail.SetLayer(k.In4_Cu)
board.Add(tail)
for ref,(x,y,*rotation) in moves.items():
    fp=board.FindFootprintByReference(ref)
    fp.SetPosition(point(x,y))
    if rotation:fp.SetOrientationDegrees(fp.GetOrientationDegrees()+rotation[0])

# Rectangular rule areas form one continuous no-footprint bed except at the
# springs and standoffs. Copper routing under solder mask can cross the bed.
old = next(z for z in board.Zones() if z.GetZoneName().startswith('V3 battery interior'))
board.Remove(old)
x0,x1,y0,y1 = 69.3,132.7,74,172
rects=[]
for left,right,top,bottom in [(98.35,103.65,76.20,81.40),(94.7,107.3,160.70,164.70),(98.35,103.65,165.80,171.00)]:
    rects.extend([(x0,y0,x1,top),(x0,top,left,bottom),(right,top,x1,bottom)])
    y0=bottom
rects.append((x0,y0,x1,y1))
for n,(left,top,right,bottom) in enumerate(rects,1):
    z=k.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetLayer(k.B_Cu)
    z.SetZoneName(f'V4 flat pack bed {n:02d}')
    z.SetDoNotAllowFootprints(True)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowZoneFills(False)
    outline=z.Outline();outline.NewOutline()
    for x,y in [(left,top),(right,top),(right,bottom),(left,bottom)]:outline.Append(point(x,y))
    board.Add(z)
k.SaveBoard(str(output/src.name.replace('v3','v4')),board)
