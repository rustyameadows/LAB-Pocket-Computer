"""Make unpopulated PCB top sections and nominal LCD blanks for a snap-fit trial."""
import json,sys,runpy
from pathlib import Path
from shapely import box
import manifold3d as m
root=Path(sys.argv[1]);scratch=Path(sys.argv[2]);scratch.mkdir(parents=True,exist_ok=True)
tools=runpy.run_path(str(root/'source/build-carriers-r5.py'))
for size,p in json.loads((root/'source/panel-envelopes-r5.json').read_text()).items():
    W,H,A=p['board_width'],p['board_height'],p['active'];cx=101;cy=192-H+W/2
    # Full-width top segment cut square across the unused lower board, with native top R2 corners.
    lower=-W/2-9;top=W/2
    body=box(-W/2+2,lower+2,W/2-2,top-2).buffer(2,quad_segs=20)
    hx,hy=json.loads((root/'source/mount-datums-r5.json').read_text())[size]['hole_board_xy']
    board=tools['extrude'](body,0,1.60)-m.Manifold.cylinder(2,1.15,1.15,64).translate((hx-cx,cy-hy,-.2))
    # Camera flex pass-through, maintained at the host's R4 position.
    x,y=(128.8,73.62) if size=='34' else (132,68.235)
    from shapely import LineString
    slot=LineString([(x-cx,cy-y-5),(x-cx,cy-y+5)]).buffer(2,quad_segs=24)
    board=board-tools['extrude'](slot,-.2,1.8)
    l=-A/2-p['active_left'];t=A/2+p['active_top'];d=p['thickness']
    outline=box(l+.30,t-p['height']+.30,l+p['width']-.30,t-.30).buffer(.30,quad_segs=12)
    lcd=tools['extrude'](outline,0,d)-tools['extrude'](box(-A/2,-A/2,A/2,A/2),d-.28,d+.2)
    tools['mesh'](board,scratch/f'{size}-PCB-fit-section-r5.stl');tools['mesh'](lcd,scratch/f'{size}-LCD-fit-blank-r5.stl')
