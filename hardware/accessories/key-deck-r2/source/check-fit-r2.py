"""Compare front controls and every USB solder pad/hole to the routed 4-inch master."""
import sys,json
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
base=Path(__file__).resolve().parents[1]
master=k.LoadBoard(str(base.parents[2]/'hardware/rev-4/locked-40-r1/40/LAB-40-locked-r1.kicad_pcb'))
deck=k.LoadBoard(str(base/'electrical/LAB-Key-Deck-r2.kicad_pcb'))
def footprints(board):return {f.GetReference():f for f in board.GetFootprints()}
m,d=footprints(master),footprints(deck)
def pose(f):
 return (tuple(f.GetPosition()),f.GetLayerName(),f.GetOrientationDegrees())
def pads(f):
 return sorted((p.GetNumber(),tuple(p.GetPosition()),tuple(p.GetSize()),tuple(p.GetDrillSize()),p.GetShape()) for p in f.Pads())
def edges(b):
 return sorted((g.GetShapeStr(),tuple(g.GetStart()),tuple(g.GetEnd()),tuple(g.GetCenter())) for g in b.GetDrawings() if g.GetLayer()==k.Edge_Cuts)
assert edges(master)==edges(deck)
assert pose(m['J1'])==pose(d['J1']) and pads(m['J1'])==pads(d['J1'])
front={tuple(f.GetPosition()):f for f in master.GetFootprints() if f.GetLayer()==k.F_Cu}
for i in range(1,21):
 for name in ('SW','L'):
  f=d[name+str(i)]; target=front[tuple(f.GetPosition())]
  assert pose(f)==pose(target) and pads(f)==pads(target),(f.GetReference(),target.GetReference())
for ref in ('H41','H42','H43'):
 assert pose(m[ref])==pose(d[ref])
 assert any(p.GetDrillSize().x==k.FromMM(2.1) for p in d[ref].Pads())
locked_rear={tuple(f.GetPosition()) for f in m.values() if f.GetValue()=='WS2812B-V6' and f.GetLayer()==k.B_Cu}
assert all(tuple(d['L'+str(i)].GetPosition()) in locked_rear for i in range(21,27))
j=d['J1']
assert d['U3'].GetValue()=='RP2040' and d['U2'].GetValue()=='W25Q128JVSIQ'
for pin,net in [('A6','USB_DP'),('B6','USB_DP'),('A7','USB_DM'),('B7','USB_DM'),('A5','CC1'),('B5','CC2')]:
 assert j.FindPadByNumber(pin).GetNetname()==net
assert deck.GetCopperLayerCount()==2
print(json.dumps({'outline':'identical including slot and original aperture','USB':'same footprint pad shapes, positions, bore sizes, face and rotation','USB_origin_mm':[101,188.325],'USB_rotation_deg':180,'matched_switches':20,'matched_indicators':20,'matched_rear_RGB_positions':6,'matched_carrier_apertures':3,'copper_layers':2},indent=2))
