"""Create paired native R5 projects from R4. Run with KiCad's system Python."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
p = argparse.ArgumentParser(description=__doc__)
for key in ('r4', 'out'):
    p.add_argument(key,type=Path)
args = p.parse_args()
r4, out = args.r4, args.out
shutil.copytree(r4/'libraries',out/'libraries',dirs_exist_ok=True)
shutil.copytree(r4/'datasheets',out/'datasheets',dirs_exist_ok=True)
panels=json.loads((r4/'source/panel-envelopes-r4.json').read_text())
def vec(x,y): return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p): return (p.x/1e6,p.y/1e6)
for size,panel in panels.items():
    src=r4/size
    dest=out/size
    dest.mkdir(exist_ok=True)
    for path in src.iterdir():
        if path.suffix in ('.kicad_sch','.kicad_sym','.kicad_pro') or path.name in ('fp-lib-table','sym-lib-table'):
            (dest/path.name.replace('-r4','-r5')).write_text(path.read_text().replace(size+'-r4',size+'-r5').replace('S31 layout R4','S31 layout R5'))
    old=next(src.glob('*.kicad_pcb'))
    board=k.LoadBoard(str(old))
    top=192-panel['board_height']
    margin=(panel['board_width']-panel['active'])/2
    dx=panel['width']/2-panel['active_left']-panel['active']/2
    dy=margin-panel['screen_pad']-panel['active_top']
    panel.update(glass_shift_x=round(dx,4),glass_shift_y=round(dy,4),active_margin=round(margin,4))
    shift=vec(round(dx,4),round(dy,4))
    for fp in board.GetFootprints():
        fp.SetSheetfile(fp.GetSheetfile().replace('-r4','-r5'))
        if fp.GetReference() == 'J601': fp.Move(shift)
    for item in board.GetDrawings():
        if not isinstance(item,k.PCB_SHAPE): continue
        x,y=xy(item.GetCenter())
        # Glass, active pixels and the folded LCD ribbon move together. Camera datums stay fixed.
        if item.GetLayer()==k.Dwgs_User or (item.GetLayer()==k.F_Fab and not (63<y<84 and 93<x<136)):
            item.Move(shift)
    mounts=out/'source'/'mount-datums-r5.json'
    if mounts.exists():
        data=json.loads(mounts.read_text())[size]
        # A small non-plated mechanical bore keys the carrier against sliding along the PCB.
        x,y=data['hole_board_xy']
        bore=k.PCB_SHAPE(board);bore.SetShape(k.SHAPE_T_CIRCLE);bore.SetLayer(k.Edge_Cuts)
        bore.SetCenter(vec(x,y));bore.SetEnd(vec(x+1.15,y));bore.SetWidth(k.FromMM(.05))
        board.Add(bore)
    if size=='34':
        refs=['D601','U18','C49','R62','C111']
        fps={f.GetReference():f for f in board.GetFootprints()}
        def bounds(f):
            bb=f.GetBoundingBox(False,False)
            return tuple(v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()))
        occupied=[bounds(f) for r,f in fps.items() if not f.IsFlipped() and r not in refs]
        bb=next(z.GetBoundingBox() for z in board.Zones() if z.GetZoneName().startswith('Camera flex'))
        occupied.append((*xy(bb.GetOrigin()),*xy(bb.GetEnd())))
        jx,jy=xy(fps['J601'].GetPosition());occupied.append((jx-11,jy+3.3,jx+11,113.5))
        for ref in refs:
            f=fps[ref];original=f.GetOrientationDegrees();options=[]
            for rot in (0,90):
                f.SetOrientationDegrees(original+rot)
                a,b,A,B=bounds(f)
                for i in range(-40,41):
                    for j in range(-32,33):
                        u,v=i/4,j/4
                        q=(a+u,b+v,A+u,B+v)
                        if any(q[0]<X+.04 and q[2]>x-.04 and q[1]<Y+.04 and q[3]>y-.04 for x,y,X,Y in occupied):continue
                        options.append((u*u+v*v+.30*(rot!=0),u,v,rot,q))
            if not options:raise ValueError(ref)
            _,u,v,rot,q=min(options);f.SetOrientationDegrees(original+rot);f.Move(vec(u,v));occupied.append(q)
            print(ref,u,v,rot)
    drawing=out/'source'/f'carrier-plan-{size}-r5.json'
    if drawing.exists():
        plan=json.loads(drawing.read_text())
        def draw(layer,points):
            for a,b in zip(points,points[1:]):
                seg=k.PCB_SHAPE(board);seg.SetShape(k.SHAPE_T_SEGMENT);seg.SetLayer(layer)
                seg.SetStart(vec(*a));seg.SetEnd(vec(*b));seg.SetWidth(k.FromMM(.10));board.Add(seg)
        draw(k.User_1,plan['outline'])
        for x,y in plan['seats']:
            draw(k.User_2,[(x+a,y+b) for a,b in ((-.60,-1.725),(.60,-1.725),(.60,1.725),(-.60,1.725),(-.60,-1.725))])
    output=dest/old.name.replace('-r4','-r5')
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)/output.name;k.SaveBoard(str(tmp),board);output.write_bytes(tmp.read_bytes())
(out/'source/panel-envelopes-r5.json').write_text(json.dumps(panels,indent=2)+'\n')
