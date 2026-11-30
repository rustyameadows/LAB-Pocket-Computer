from pathlib import Path
import pcbnew as k,json,sys
k.SwigPyIterator.next=k.SwigPyIterator.__next__
board=Path(sys.argv[1]);b=k.LoadBoard(str(board));result={}
for f in b.GetFootprints():
    ref=f.GetReference(); graphic=[p.GetBoundingBox() for p in f.GraphicalItems() if isinstance(p,k.PCB_SHAPE) and p.GetLayer() in (k.F_Fab,k.B_Fab)]
    fab=[v/1e6 for v in (min(v.GetLeft() for v in graphic),min(v.GetTop() for v in graphic),max(v.GetRight() for v in graphic),max(v.GetBottom() for v in graphic))] if graphic else []
    pads=[[p.GetNumber(),p.GetPosition().x/1e6,p.GetPosition().y/1e6,*[j/1e6 for j in p.GetSize()]] for p in f.Pads()]
    result[ref]=dict(fab=fab,xy=[v/1e6 for v in f.GetPosition()],rear=f.IsFlipped(),pads=pads)
Path(sys.argv[2]).write_text(json.dumps(result))
