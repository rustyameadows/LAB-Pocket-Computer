"""Export real PCB placement, pads and fabrication envelopes for Blender's mechanical additions."""
from pathlib import Path
import argparse,json,math
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
def xy(p):return [p.x/1e6,p.y/1e6]
def main(pcb,output):
    board=k.LoadBoard(str(pcb));parts={}
    for f in board.GetFootprints():
        geom=[g.GetBoundingBox() for g in f.GraphicalItems() if isinstance(g,k.PCB_SHAPE) and g.GetLayer() in [k.F_Fab,k.B_Fab]]
        fab=None if not geom else [min(g.GetLeft() for g in geom)/1e6,min(g.GetTop() for g in geom)/1e6,max(g.GetRight() for g in geom)/1e6,max(g.GetBottom() for g in geom)/1e6]
        parts[f.GetReference()]=dict(xy=xy(f.GetPosition()),angle=f.GetOrientationDegrees(),back=f.IsFlipped(),fab=fab,
                                     pads=[[p.GetNumber(),*xy(p.GetPosition()),*xy(p.GetSize())] for p in f.Pads()])
    zones={}
    for z in board.Zones():
        bounds=z.GetBoundingBox()
        zones[z.GetZoneName()]=[*xy(bounds.GetOrigin()),*xy(bounds.GetEnd())]
    output.write_text(json.dumps(dict(parts=parts,zones=zones)))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('board',type=Path);a.add_argument('output',type=Path);args=a.parse_args();main(args.board,args.output)
