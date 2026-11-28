"""Fit a stroke alphabet to the 68 R5 positions. Indexes describe positions, not electrical routing."""
import argparse
import json
from pathlib import Path
import re

# Each vertex is (column, row) on a 5 by 7 design grid. Slashes lift the pen.
STROKES = {
 'A':'06 02 20 42 46 / 04 44',
 'B':'06 00 30 41 42 33 03 / 33 44 45 36 06',
 'C':'41 30 10 01 05 16 36 45',
 'D':'06 00 20 41 45 26 06',
 'E':'40 00 06 46 / 03 33',
 'F':'40 00 06 / 03 33',
 'G':'30 10 01 05 16 36 45 44 24',
 'H':'00 06 / 40 46 / 03 43',
 'I':'00 40 / 20 26 / 06 46',
 'J':'20 40 45 36 16 05 04',
 'K':'00 06 / 40 03 46',
 'L':'00 06 46',
 'M':'06 00 23 40 46',
 'N':'06 00 46 40',
 'O':'10 30 41 45 36 16 05 01 10',
 'P':'06 00 30 41 42 33 03',
 'Q':'10 30 41 44 35 15 04 01 10 / 23 46',
 'R':'06 00 30 41 42 33 03 / 23 46',
 'S':'41 30 10 01 02 13 33 44 45 36 16 05',
 'T':'00 40 / 20 26',
 'U':'00 05 16 36 45 40',
 'V':'00 02 26 42 40',
 'W':'00 06 23 46 40',
 'X':'00 46 / 40 06',
 'Y':'00 23 40 / 23 26',
 'Z':'00 40 06 46',
 '0':'10 30 41 45 36 16 05 01 10 / 05 41',
 '1':'02 20 26 / 16 36',
 '2':'01 10 30 41 42 06 46',
 '3':'00 30 41 42 33 23 / 33 44 45 36 06',
 '4':'36 30 04 44',
 '5':'40 00 03 33 44 45 36 06',
 '6':'30 20 01 05 16 36 45 44 33 03',
 '7':'00 40 16',
 '8':'10 30 41 42 23 02 01 10 / 23 44 45 36 16 05 04 23',
 '9':'43 13 02 01 10 30 41 45 36 16',
}


def positions(rev):
    h=json.loads((rev/'s31-r6/front-led-study-r4/LAB-S31-led-compositions-r4.json').read_text())['placements']['40']
    pcb=(rev/'s31-r5/40/LAB-Pocket-S31-40-r5.kicad_pcb').read_text()
    labels={int(n):(float(x),float(y)) for n,x,y in re.findall(r'\(gr_text "(\d{2})"\s+\(at ([\d.]+) ([\d.]+)',pcb)}
    pts=list(map(tuple,h['existing']))
    for r in range(4):
        first=pts[r*5]
        pitch=pts[1][0]-pts[0][0]
        for y in (first[1],labels[5*r+1][1]):
            pts.extend((first[0]+(i-.5)*pitch,y) for i in range(6))
    assert len(set(pts))==68
    return pts,h['edges']


def stepped_line(rows,xa,ya,xb,yb):
    # Choose a monotone path. Independently snapping each row can make the leg
    # of R double back when a four-site row follows an eight-site row.
    if ya>yb:xa,ya,xb,yb=xb,yb,xa,ya
    direction=(xb>xa)-(xb<xa)
    slope=(xb-xa)/(yb-ya)
    states={x:((x-xa)**2*3,[(x,ya)]) for x in rows[ya]}
    for y in range(ya+1,yb+1):
        target=xa+slope*(y-ya)
        next_states={}
        for x in rows[y]:
            options=[(cost+.35*(x-prev-slope)**2,path) for prev,(cost,path) in states.items()
                     if (x-prev)*direction>=0 and (direction or x==prev)]
            if options:
                cost,path=min(options,key=lambda pair:pair[0])
                next_states[x]=(cost+(x-target)**2*(3 if y==yb else 1),path+[(x,y)])
        states=next_states
    return min(states.values(),key=lambda pair:pair[0])[1]


def raster(stroke,sites,xmap,ymap):
    rows={}
    for x,y in sites: rows.setdefault(y,[]).append(x)
    dots=set()
    for polyline in stroke.split(' / '):
        verts=[(xmap[int(p[0])],ymap[int(p[1])]) for p in polyline.split()]
        for (xa,ya),(xb,yb) in zip(verts,verts[1:]):
            if ya==yb:
                for x in rows[ya]:
                    if min(xa,xb)<=x<=max(xa,xb):dots.add((x,ya))
                continue
            dots.update(stepped_line(rows,xa,ya,xb,yb))
    return dots


def build(rev):
    points,edges=positions(rev)
    xs=sorted({p[0] for p in points});ys=sorted({p[1] for p in points})
    logical=[(xs.index(x),ys.index(y)) for x,y in points]
    glyphs={}
    for mode in ('portrait','docked'):
        # Docked is a physical 90° counterclockwise turn, screen on the left.
        oriented=logical if mode=='portrait' else [(y,10-x) for x,y in logical]
        sites={p:i for i,p in enumerate(oriented)}
        xmap,ymap=([0,2,4,8,10],[0,1,2,4,5,6,7]) if mode=='portrait' else ([0,2,4,5,6],[0,2,3,4,6,8,10])
        glyphs[mode]={c:sorted(sites[p] for p in raster(path,sites,xmap,ymap)) for c,path in STROKES.items()}
        # The middle of the field falls between continuous columns. Centre the bars
        # on a real, uninterrupted stem for I and T.
        stem=4
        left,right=(0,8) if mode=='portrait' else (1,7)
        top,bottom=0,ymap[-1]
        upright={p for p in sites if p[0]==stem and top<=p[1]<=bottom}
        crown={p for p in sites if p[1]==top and left<=p[0]<=right}
        foot={p for p in sites if p[1]==bottom and left<=p[0]<=right}
        for letter,dots in [('I',upright|crown|foot),('T',upright|crown)]:
            glyphs[mode][letter]=sorted(sites[p] for p in dots)
        assert len(set(map(tuple,glyphs[mode].values())))==36
    return dict(points=points,edges=edges,alphabet=''.join(STROKES),glyphs=glyphs)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('rev4',type=Path);ap.add_argument('out',type=Path)
    a=ap.parse_args();a.out.write_text(json.dumps(build(a.rev4),separators=(',',':'))+'\n')
