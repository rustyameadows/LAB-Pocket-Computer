"""Build a reversible optical comparison from subsets of the R2 clearance-checked maps."""
import argparse
import json
import math
from pathlib import Path
import re


def star_additions(small):
    fixed = small['existing'] + small['layouts']['stars1']
    candidates = [p for p in small['layouts']['stars2'] if p not in fixed]
    x0, _, x1, _ = small['edges']
    sectors = [[] for _ in range(12)]
    for x,y in candidates:
        col = min(2, int((x-x0)*3/(x1-x0)))
        row = min(3, int((y-115.7)*4/(190-115.7)))
        sectors[row*3 + col].append([x,y])
    additions = []
    for _ in range(2):
        for sector in sectors:
            point = max(sector,key=lambda p:min(math.dist(p,q) for q in fixed+additions))
            additions.append(point)
            sector.remove(point)
    return additions


def options(source):
    small = source['34']
    stars = star_additions(small)
    variants = {}
    for size, h in source.items():
        base_x, y0 = h['existing'][0]
        pitch = h['existing'][1][0]-base_x
        reference_x, _ = small['existing'][0]
        reference_pitch = small['existing'][1][0]-reference_x
        layer = h['layouts']
        chosen_stars = []
        for x,y in stars:
            projected = (base_x+(x-reference_x)*pitch/reference_pitch, y)
            candidate = min(layer['stars2'],key=lambda p:math.dist(p,projected))
            assert math.dist(candidate,projected)<.003
            chosen_stars.append(candidate)
        between = [round(y0+12.75+i*17,3) for i in range(3)]
        woven = [[base_x+column*pitch, y] for y in between for column in (.5,1.5,2.5,3.5)]
        woven += [[base_x+column*pitch, y] for y in [round(y0-4.25,3)]+between for column in (0,2,4)]
        maps = {}
        for pattern, additions in [('stars',chosen_stars),('weave',woven)]:
            base = layer[pattern+'1']
            assert set(map(tuple,additions)) <= set(map(tuple,layer[pattern+'2']))
            assert len(set(map(tuple,base+additions))) == len(base)+24
            maps[pattern] = {'original':base, 'additional':additions}
        variants[size] = {key:h[key] for key in ['keys','existing','edges']}
        variants[size]['patterns'] = maps
    return variants


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('r2_gallery',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    payload=re.search(r'<script id="payload" type="application/json">(.*?)</script>',args.r2_gallery.read_text(),re.S)
    data=json.loads(payload.group(1))
    data['placements']=options(data['placements'])
    html=Path(__file__).with_name('gallery-template-r3.html').read_text()
    args.out.write_text(html.replace('__PAYLOAD__',json.dumps(data,separators=(',',':'))))
