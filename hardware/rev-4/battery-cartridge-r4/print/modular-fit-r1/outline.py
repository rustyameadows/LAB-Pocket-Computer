"""Export KiCad's filled outline (including internal cut-outs) in front-print coordinates."""
import sys,json
from pathlib import Path
import pcbnew
board=pcbnew.LoadBoard(sys.argv[1])
shape=pcbnew.SHAPE_POLY_SET()
assert board.GetBoardPolygonOutlines(shape,False) and shape.OutlineCount()==1
def points(c):
    return [[c.CPoint(i).x/1e6-61,192-c.CPoint(i).y/1e6] for i in range(c.PointCount())]
rings=[points(shape.Outline(0))]+[points(shape.Hole(0,k)) for k in range(shape.HoleCount(0))]
Path(sys.argv[2]).write_text(json.dumps(rings))
