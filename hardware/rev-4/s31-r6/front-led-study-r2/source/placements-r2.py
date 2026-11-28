"""Extend the R1 woven grid and star field inside the native S31 mechanical clearances."""
import argparse
import json
import math
from pathlib import Path
import random
import runpy


def serpentine(points, start, band):
    # Enter from the last existing indicator (lower right) and work up in short passes.
    rows = {}
    for x, y in points:
        rows.setdefault(math.floor((192-y)/band), []).append((x,y))
    ordered = []
    for n in sorted(rows):
        row = sorted(rows[n])
        if math.dist(start, row[-1]) < math.dist(start, row[0]):
            row.reverse()
        ordered.extend(row)
        start = row[-1]
    return ordered


def generate(revisions):
    r1 = revisions / 's31-r6/front-led-study-r1'
    geometry = runpy.run_path(str(r1 / 'source/placements-r1.py'))
    previous = json.loads((r1 / 'LAB-S31-front-led-placements-r1.json').read_text())
    hosts = [geometry['host'](revisions, s) for s in ('34','40')]
    for h in hosts:
        h['hits'] = [(name, rect) for name, rect in h['hits'] if rect[3] > 113]
    margin = geometry['MARGIN']
    def project(h, pt):
        return geometry['board_point'](h, *pt)
    def both_clear(point):
        return all(min(geometry['clearances'](h,project(h,point))) >= margin for h in hosts)
    def norm(h, point):
        return ((point[0]-h['keys'][0][0])/h['pitch'], point[1])
    small = hosts[0]
    old = previous['34']['layouts']
    warp = [norm(small,p) for p in old['weave']]
    fixed = [norm(small,p) for p in small['originals']]
    def separated(candidate, others, axis_gap):
        x,y = project(small,candidate)
        return all(max(abs(x-xx),abs(y-yy)) >= axis_gap-1e-6
                   for xx,yy in (project(small,p) for p in others))
    def add_woven(point):
        if both_clear(point) and separated(point, warp+fixed, 2.10):
            warp.append(point)

    # Eight courses per 17 mm key row. Where the switch body interrupts a diagonal,
    # its two neighbours continue through the narrow inter-key lane.
    y0=small['originals'][0][1]
    step=(small['keys'][5][1]-small['keys'][0][1])/8
    for course in range(-2,33):
        y = round(y0+course*step,3)
        for column in range(-4,21):
            if (column-course)%2 == 0:
                add_woven((column/4, y))
        # At odd courses the quarter-pitch sites flank the key but enter its courtyard.
        # A shallow meander carries a strand through each usable lane.
        if course%2:
            for lane in range(-1,5):
                shift = .075 if (course//2+lane)%2 else -.075
                add_woven((lane+.5+shift,y))

    # Double the lateral sampling across the exposed strips above, between and below
    # switch bodies. Alternate slight vertical offsets to make the cross threads legible.
    for row in range(5):
        band = y0 - 4.25 + 17*row
        for column in range(-4,21):
            if column%2:
                offset = .35 if (column//2+row)%2 else -.35
                add_woven((column/4,round(band+offset,3)))

    # Start from the delivered R1 stars. A seeded random dart sampler keeps the irregular
    # spacing, with the same count as the weave for an equal-pixel comparison.
    stars = [norm(small,p) for p in old['stars']]
    rng = random.Random(17319)
    minimum_distance = 3.25
    for attempt in range(420000):
        if len(stars) == len(warp):
            break
        if attempt in (12000,30000,60000,90000,130000):
            minimum_distance -= .20
        p = (rng.uniform(-.88,4.88),rng.uniform(116.05,189.8))
        q = project(small,p)
        if not both_clear(p) or not separated(p,stars+fixed,2.12):
            continue
        if all(math.dist(q,project(small,n)) >= minimum_distance for n in stars+fixed):
            stars.append(p)
    assert len(stars)==len(warp), (len(stars),len(warp))
    result = {}
    for h in hosts:
        def addressed(uv):
            return serpentine([project(h,p) for p in uv],h['originals'][-1],4.25)
        prior = previous[h['size']]['layouts']
        mapped = {'weave1':prior['weave'],'weave2':addressed(warp),
                  'stars1':prior['stars'],'stars2':addressed(stars)}
        # Use the EXACT delivered R1 star coordinates on the 4-inch too.
        # They were rounded independently to 0.001 mm on the two boards.
        for oldkey,newkey in [('weave1','weave2'),('stars1','stars2')]:
            by_proj={project(h,norm(small,p)):tuple(q) for p,q in zip(
                old['weave' if oldkey=='weave1' else 'stars'], mapped[oldkey])}
            mapped[newkey]=[by_proj.get(p,p) for p in mapped[newkey]]
            assert set(map(tuple,mapped[oldkey])) <= set(mapped[newkey])
        checks={}
        for name,ps in mapped.items():
            pts=[tuple(p) for p in ps]
            obstacle=min(min(geometry['clearances'](h,p)) for p in pts)
            pair=min(max(abs(x-xx),abs(y-yy))-2*h['half']
                     for i,(x,y) in enumerate(pts) for xx,yy in pts[:i]+h['originals'])
            assert min(pair,obstacle)>=margin,(h['size'],name,obstacle,pair)
            checks[name]={'added':len(pts),'front_total':len(pts)+20,
                'min_host_clearance_mm':round(obstacle,3),'min_pixel_clearance_mm':round(pair,3)}
        result[h['size']] = dict(edges=h['edges'], keys=h['keys'], existing=h['originals'],
            accessory_low_edge_y_mm=round(h['visible'],3), layouts=mapped, checks=checks)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('revisions',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    data=generate(args.revisions)
    args.out.write_text(json.dumps(data,indent=1)+'\n')
    for size,h in data.items():
        print(size,h['checks'])
