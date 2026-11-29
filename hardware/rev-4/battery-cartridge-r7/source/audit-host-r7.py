"""Audit exact rear spring pad sites against the locked board. Placement review only."""
import sys,json
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root,out=[Path(a) for a in sys.argv[1:]]
board=next((root/'locked-40-r1/40').glob('*.kicad_pcb'))
b=k.LoadBoard(str(board))
overlay=k.LoadBoard(str(out/'electrical/LAB-40-host-contact-placement-only-r7.kicad_pcb'))
report={}
for f in overlay.GetFootprints():
    p=f.FindPadByNumber('1');bb=f.GetBoundingBox(False,False)
    hits=[]
    for of in b.GetFootprints():
        if of.GetLayer()!=k.B_Cu: continue
        if bb.Intersects(of.GetBoundingBox(False,False)): hits.append(of.GetReference())
    bb=p.GetBoundingBox()
    copper=[]
    for it in b.GetTracks():
        if it.GetLayer()!=k.B_Cu and not isinstance(it,k.PCB_VIA):continue
        if bb.Intersects(it.GetBoundingBox()):copper.append(it.GetNetname())
    report[f.GetReference()]={'net':p.GetNetname(),'rear_footprint_box_hits':sorted(hits),'existing_trace_or_via_box_hits':sorted(set(copper))}
u=b.FindFootprintByReference('U2')
report['data_host_pins']={p.GetNumber():p.GetNetname() for p in u.Pads() if p.GetNumber() in ('3','4')}
report['mount_centers_mm']={n:[round(k.ToMM(a),3) for a in b.FindFootprintByReference(n).GetPosition()] for n in ('H901','H902')}
report['source_board']=board.name
(out/'validation/locked-host-r7.json').write_text(json.dumps(report,indent=2)+'\n')
