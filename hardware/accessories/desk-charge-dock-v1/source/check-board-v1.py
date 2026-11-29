"""Inspect front outer-layer copper and the rear guide strips in the released KiCad board."""
import json, hashlib
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
locked=root.parents[1]/'rev-4/locked-40-r1'
source=next((locked/'40').glob('*.kicad_pcb'))
board=k.LoadBoard(str(source))
def rect(x1,y1,x2,y2):
    return k.BOX2I(k.VECTOR2I(k.FromMM(x1),k.FromMM(y1)),k.VECTOR2I(k.FromMM(x2-x1),k.FromMM(y2-y1)))
def inspect_pad(x,ymin,ymax):
    # HitTest accepts a bounding rectangle. Include 0.20 mm nominal reservation.
    box=rect(x-2.20,ymin-.20,x+2.20,ymax+.20)
    found=[]
    for tr in board.GetTracks():
        if tr.Type()!=k.PCB_VIA_T and tr.GetLayer()!=k.F_Cu: continue
        if tr.HitTest(box,False,0):
            found.append({'net':tr.GetNetname(),'type':'via' if tr.Type()==k.PCB_VIA_T else 'track','uuid':tr.m_Uuid.AsString()})
    pad_hits=[f.GetReference() for f in board.GetFootprints() for p in f.Pads() if p.IsOnLayer(k.F_Cu) and p.GetBoundingBox().Intersects(box)]
    return {'candidate_center_x_mm':x,'native_y_min_max':[ymin,ymax],'copper_hits':found,'existing_pads':pad_hits}
pads={'+5 V':inspect_pad(125,184.75,189.25),'GND':inspect_pad(77,184.75,190.25)}
guides={}
for name,x,w in [('left',101-31.45,1.45),('right',101+38.8,1.10)]:
    sweep=rect(x-w/2,192-11.33,x+w/2,192)
    guides[name]=[f.GetReference() for f in board.GetFootprints() if f.GetLayer()==k.B_Cu and f.GetBoundingBox(False,False).Intersects(sweep)]
    assert not guides[name],guides
netmap={p.GetNumber():p.GetNetname() for f in board.GetFootprints() if f.GetReference()=='U11' for p in f.Pads()}
zones=[z for z in board.Zones() if 'Johanson' in z.GetZoneName()]
assert len(zones)==1 and netmap['13']=='VBUS' and netmap['5']=='USB_HIGH_CURRENT'
antenna=zones[0].GetBoundingBox()
result={'release_pcb_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'pads_front':pads,
    'antenna_box_xy_mm':[k.ToMM(a) for a in [antenna.GetLeft(),antenna.GetTop(),antenna.GetRight(),antenna.GetBottom()]],
    'left_pad_to_RF_keepout_mm':75-k.ToMM(antenna.GetRight()),'rear_strip_sweep_footprint_hits':guides,'charger_pins':netmap}
(root/'validation/board-interface-v1.json').write_text(json.dumps(result,indent=2)+'\n')
print({n:[r['net'] for r in t['copper_hits']] for n,t in pads.items()})
