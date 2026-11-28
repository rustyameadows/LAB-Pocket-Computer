"""Derive the paired R4 projects from R3. Only the twenty relocated land patterns change position."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path
import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__

def point(v): return v.x / 1e6, v.y / 1e6
def vec(x,y): return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def bounds(item):
    box=item.GetBoundingBox(False,False) if isinstance(item,k.FOOTPRINT) else item.GetBoundingBox()
    return (*point(box.GetOrigin()),*point(box.GetEnd()))
def overlaps(a,b,gap=.35):
    return a[0] < b[2]+gap and b[0] < a[2]+gap and a[1] < b[3]+gap and b[1] < a[3]+gap

def layout(old,dest,size,panel):
    src=old/size;out=dest/size;out.mkdir(exist_ok=True)
    for path in src.iterdir():
        if path.suffix in ('.kicad_pro','.kicad_sym','.kicad_sch') or path.name in ('sym-lib-table','fp-lib-table'):
            (out/path.name.replace('-r3','-r4')).write_text(path.read_text().replace(f'{size}-r3',f'{size}-r4').replace('S31 layout R3','S31 layout R4'))
    pcb=next(src.glob('*.kicad_pcb'));b=k.LoadBoard(str(pcb))
    fps={f.GetReference():f for f in b.GetFootprints()}
    refs=[f'C{i}' for i in range(21,41)]
    full_pose={ref:(point(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees()) for ref,f in fps.items()}
    gx=101-panel['width']/2;gy=192-panel['board_height']+panel['screen_pad'];bottom=gy+panel['height']
    occupied=[bounds(f) for ref,f in fps.items() if ref not in refs and not f.IsFlipped()]
    occupied.extend(bounds(z) for z in b.Zones() if 'camera flex under' in z.GetZoneName().lower())
    occupied.extend(bounds(z) for z in fps['U701'].Zones())
    jx,jy=point(fps['J601'].GetPosition());occupied.append((jx-11,jy+3.3,jx+11,bottom+2.5))
    for f in fps.values():
        for p in f.Pads():
            if p.GetDrillSize().x:
                x,y=point(p.GetPosition());w,h=point(p.GetDrillSize())
                occupied.append((x-w/2-.2,y-h/2-.2,x+w/2+.2,y+h/2+.2))
    # Find four orderly groups near the lower edge, avoiding sockets, tails and existing components.
    part=fps[refs[0]];part.SetOrientationDegrees(0);cx,cy=point(part.GetPosition())
    a,c,A,C=bounds(part);dx1,dy1,dx2,dy2=a-cx,c-cy,A-cx,C-cy
    positions=[]
    for side in (-1,-1,1,1):
        ideal_x=101+side*panel['width']*.32
        candidates=[]
        for vertical in (False,True):
            for yi in range(3,62):
                by=bottom-yi*.5
                for xi in range(int((gx+1)*2),int((gx+panel['width']-1)*2)):
                    bx=xi*.5
                    pts=[(bx,by-i*1.65) if vertical else (bx+(i-2)*2.45,by) for i in range(5)]
                    boxes=[(x+dx1,y+dy1,x+dx2,y+dy2) for x,y in pts]
                    score=(bottom-by)*1.65+abs(ideal_x-bx)+vertical*1.75
                    if any(not(gx+.55<q[0] and q[2]<gx+panel['width']-.55 and gy+.55<q[1] and q[3]<bottom-.55) or
                           any(overlaps(q,r) for r in occupied) for q in boxes):continue
                    candidates.append((score,pts,boxes))
        if not candidates:raise ValueError(f'{size} has no clear five-capacitor bank')
        _,pts,boxes=min(candidates);positions.extend(pts);occupied.extend(boxes)
    # Associate the left and right switch columns with their respective banks.
    indices=sorted(range(20),key=lambda i:((i%5)>=2 if i//5%2 else (i%5)>2,i//5,i%5))
    refs=[f'C{21+i}' for i in indices]
    for ref,(x,y) in zip(refs,positions):
        f=fps[ref];assert f.GetValue()=='100n' and {p.GetNetname() for p in f.Pads()}=={'GND','LED_5V_SW'}
        f.SetOrientationDegrees(0);f.SetPosition(vec(x,y))
    for f in fps.values():f.SetSheetfile(f.GetSheetfile().replace('-r3','-r4'))
    boardfile=out/pcb.name.replace('-r3','-r4')
    with tempfile.TemporaryDirectory() as td:
        saved=Path(td)/boardfile.name;k.SaveBoard(str(saved),b);boardfile.write_bytes(saved.read_bytes())
    checked=k.LoadBoard(str(boardfile));af={f.GetReference():f for f in checked.GetFootprints()}
    assert set(af)==set(full_pose) and len(positions)==20
    for ref,f in af.items():
        if ref in refs:
            q=bounds(f);assert q[0]>gx+.55 and q[2]<gx+panel['width']-.55 and q[1]>gy+.55 and q[3]<bottom-.55
        else:assert full_pose[ref]==(point(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees()),ref
    print(f'{size}: 20 of {len(af)} footprints moved. All C21-C40 are under the display; remaining footprint positions, rotations and sides match R3.')
    for row in range(4):print('  '+', '.join(f'{r} ({x:.2f}, {y:.2f})' for r,(x,y) in list(zip(refs,positions))[row*5:row*5+5]))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('r3',type=Path);p.add_argument('dest',type=Path);p.add_argument('size',choices=['34','40'])
    a=p.parse_args();panels=json.loads((a.r3/'source/panel-envelopes-r3.json').read_text())
    layout(a.r3,a.dest,a.size,panels[a.size])
