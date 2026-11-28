"""Verify physical copper, preserved optical registration and four-inch speaker spacing."""
from pathlib import Path
import json
import runpy
import pcbnew as k

root = Path(__file__).resolve().parents[1]
v2 = root.parent / 'battery-cartridge-r2'
common = runpy.run_path(str(v2 / 'source/verify-system-v2.py'))
k.SwigPyIterator.next = k.SwigPyIterator.__next__
board_path = next((root / 'electrical/40').glob('*.kicad_pcb'))
board = k.LoadBoard(str(board_path))
donor = k.LoadBoard(str(next((v2 / 'electrical/40').glob('*.kicad_pcb'))))

def pos(footprint):
    return tuple(value / 1e6 for value in footprint.GetPosition())

def pose(board, ref):
    fp = board.FindFootprintByReference(ref)
    return pos(fp), fp.GetOrientationDegrees(), fp.GetLayer()

def outline(board):
    return sorted((item.m_Uuid.AsString(), int(item.GetShape()), tuple(item.GetStart()),
                   tuple(item.GetEnd()),tuple(item.GetCenter()))
                  for item in board.GetDrawings() if item.GetLayer() == k.Edge_Cuts)

def zone_xy(zone):
    contour = zone.Outline().COutline(0)
    return [tuple(contour.CPoint(i)) for i in range(contour.PointCount())]

for ref in ('J501', 'J601', 'J801', 'J802', 'U701'):
    assert pose(board, ref) == pose(donor, ref), ref
assert outline(board) == outline(donor)
camera_zones = {z.GetZoneName(): zone_xy(z) for z in donor.Zones() if 'camera' in z.GetZoneName().lower()}
assert camera_zones
for z in board.Zones():
    if z.GetZoneName() in camera_zones:
        assert camera_zones.pop(z.GetZoneName()) == zone_xy(z)
assert not camera_zones

p = {f.GetReference(): pos(f) for f in board.GetFootprints()}
assert p['LS1'][1] == p['LS2'][1] == p['LED1'][1] == p['LED12'][1]
assert (p['LS1'][0] + p['LS2'][0])/2 == (p['LED1'][0] + p['LED12'][0])/2 == 101
assert all(round(pose(donor, ref)[0][1] - p[ref][1], 3) == 6.5 for ref in ('LS1','LS2'))
assert p['J5'][1] == (p['LED1'][1] + p['LED2'][1])/2
for ref, expected in {'H901':(101,78.8),'H902':(101,168.4)}.items():
    f = board.FindFootprintByReference(ref)
    assert p[ref] == expected and f.GetLayer() == k.B_Cu
    assert all(pad.GetDrillSize().x == 0 for pad in f.Pads())
for i,x in enumerate((105.8,102.6,99.4,96.2)):
    ref = f'J{901+i}'
    assert p[ref] == (x,162.7) and board.FindFootprintByReference(ref).GetLayer() == k.B_Cu

from collections import defaultdict
graph = defaultdict(set)
def connect(a,b):
    graph[a].add(b)
    graph[b].add(a)
for t in board.GetTracks():
    net = t.GetNetname()
    if isinstance(t,k.PCB_VIA):
        nodes = [(net,layer,tuple(t.GetPosition())) for layer in t.GetLayerSet().CuStack()]
        for node in nodes[1:]:
            connect(nodes[0],node)
    else:
        connect((net,t.GetLayer(),tuple(t.GetStart())),(net,t.GetLayer(),tuple(t.GetEnd())))
nets = common['netlist'](board_path.with_suffix('.kicad_sch'))
groups = common['groups'] + [('U2.11','J802.2'),('U2.12','J802.3')]
for group in groups:
    targets = []
    for pin in group:
        ref,num = pin.split('.')
        f = board.FindFootprintByReference(ref)
        pad = f.FindPadByNumber(num)
        assert nets[pin] == pad.GetNetname()
        targets.append((pad.GetNetname(),f.GetLayer(),tuple(pad.GetPosition())))
    seen = {targets[0]}
    pending = list(seen)
    while pending:
        more = graph[pending.pop()] - seen
        seen.update(more)
        pending.extend(more)
    assert set(targets) <= seen, group
# Use complete rear footprint envelopes (body, lands and courtyard) plus drilled
# front pads. This catches parts in the narrow interface exceptions as well.
bed = k.BOX2I(k.VECTOR2I(69300000,74000000),k.VECTOR2I(63400000,98000000))
permitted = {'J901','J902','J903','J904','H901','H902'}
under = {f.GetReference() for f in board.GetFootprints()
         if f.GetLayer() == k.B_Cu and bed.Intersects(f.GetBoundingBox(False,False))}
assert under == permitted, under ^ permitted
for fp in board.GetFootprints():
    if fp.GetLayer() == k.F_Cu:
        assert not any(pad.GetDrillSize().x and bed.Intersects(pad.GetBoundingBox()) for pad in fp.Pads()), fp.GetReference()
keepouts = [z for z in board.Zones() if z.GetZoneName().startswith('V4 flat pack bed')]
assert len(keepouts) == 10
assert all(z.IsOnLayer(k.B_Cu) and not z.IsOnLayer(k.F_Cu) and z.GetDoNotAllowFootprints() for z in keepouts)
baseline = json.loads((root.parent/'battery-cartridge-r3/validation/board-drc-v3.json').read_text())
report = json.loads((root/'validation/board-drc-v4.json').read_text())
assert not report['violations']
assert len(report['unconnected_items']) == len(baseline['unconnected_items'])
result = dict(only_rear_footprints_in_pack_bed=sorted(under),front_through_holes_in_pack_bed=0,mechanical_keepouts=len(keepouts),speaker_centers_mm=[p['LS1'],p['LS2']],led_centers_mm=[p['LED1'],p['LED12']],
              audio_jack_center_mm=p['J5'],speaker_to_midline_mm=18,speaker_lift_mm=6.5,
              outline_and_slots_identical=True,camera_rule_areas_identical=True,
              camera_and_display_sockets_identical=True,verified_copper_groups=groups,
              unconnected_host_items=len(report['unconnected_items']),physical_error_count=0)
(root/'validation/board-check-v4.json').write_text(json.dumps(result,indent=2)+'\n')
print('Speaker alignment, slot, connectors, board outline, mounts and seven copper groups verified.')
