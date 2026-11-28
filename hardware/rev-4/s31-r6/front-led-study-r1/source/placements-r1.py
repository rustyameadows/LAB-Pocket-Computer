"""Make four front-face LED layout studies from the native hosts and installed trim."""
import argparse
import json
import math
from pathlib import Path
import random
import struct

import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
MM = 1_000_000
MARGIN = 0.35  # extra separation beyond the complete LED footprint envelope
SIZES = ('34', '40')


def box(rect):
    return tuple(v / MM for v in (rect.GetLeft(), rect.GetTop(), rect.GetRight(), rect.GetBottom()))


def stl_min_y(path):
    data = path.read_bytes()
    triangles, = struct.unpack_from('<I', data, 80)
    assert len(data) == 84 + 50 * triangles
    return min(min(face[4], face[7], face[10]) for face in struct.iter_unpack('<12fH', data[84:]))


def point(item):
    return tuple(v / MM for v in item.GetPosition())


def host(revisions, size):
    r5, r6 = (revisions / f's31-r{n}' for n in (5, 6))
    pcb = k.LoadBoard(str(r5 / size / f'LAB-Pocket-S31-{size}-r5.kicad_pcb'))
    footprints = {f.GetReference(): f for f in pcb.GetFootprints()}
    keys = [point(footprints[f'SW{i}']) for i in range(1, 21)]
    originals = [point(footprints[f'LED{i}']) for i in range(13, 33)]
    outline = [d for d in pcb.GetDrawings() if d.GetLayer() == k.Edge_Cuts and d.GetShapeStr() in ('Line', 'Arc')]
    ends = [p for d in outline for p in (d.GetStart(), d.GetEnd())]
    left, right = (fn(p.x for p in ends) / MM for fn in (min, max))
    top, bottom = (fn(p.y for p in ends) / MM for fn in (min, max))
    hits = []
    for name, fp in footprints.items():
        if fp.GetLayer() == k.F_Cu:
            hits.append((name, box(fp.GetBoundingBox(False, False))))
        else:
            for pad in fp.Pads():
                if pad.IsOnLayer(k.F_Cu) or max(pad.GetDrillSize()) > 0:
                    hits.append((name, box(pad.GetBoundingBox())))
    for drawing in pcb.GetDrawings():
        if drawing.GetLayer() == k.F_SilkS or (
            drawing.GetLayer() == k.Edge_Cuts and drawing.GetShapeStr() == 'Circle'
        ):
            hits.append(('board detail', box(drawing.GetBoundingBox())))
    for z in pcb.Zones():
        if z.GetIsRuleArea() and z.GetLayerSet().Contains(k.F_Cu):
            hits.append((z.GetZoneName(), box(z.GetBoundingBox())))
    fit = json.loads((r5 / 'validation/nominal-fit-r5.json').read_text())[size]
    carrier_y = fit['xy_center_kicad'][1]
    visible_after = max(
        carrier_y - stl_min_y(r6 / 'source' / f'LAB-S31-{size}-{part}-installed-r6.stl')
        for part in ('lcd-carrier', 'squiggle-accessory')
    )
    extents = box(footprints['LED13'].GetBoundingBox(False, False))
    half = max(extents[2] - extents[0], extents[3] - extents[1]) / 2
    return dict(size=size, edges=(left, top, right, bottom), hits=hits, half=half,
                visible=visible_after, keys=keys, originals=originals, pitch=keys[1][0]-keys[0][0])


def clearances(h, p):
    x, y = p
    left, _, right, bottom = h['edges']
    half = h['half']
    yield min(x-left, right-x, bottom-y) - half - 1.0
    yield y - h['visible'] - half
    for _, (l, t, r, b) in h['hits']:
        # Signed axis-aligned separation is conservative at diagonally opposed corners.
        yield max(l-x, x-r, t-y, y-b) - half


def board_point(h, u, y):
    return round(h['keys'][0][0] + u*h['pitch'], 3), round(y, 3)


def placements(hosts):
    y0 = hosts[0]['originals'][0][1]
    row = hosts[0]['keys'][5][1] - hosts[0]['keys'][0][1]
    grid = [(c/2, y0+r*row) for r in range(5) for c in range(9) if r==4 or c%2]
    weave = grid + [(c-.5, y0+(r+.5)*row) for r in range(4) for c in range(6)]

    rng = random.Random(44271)
    stars = []
    while len(stars) < 40:
        candidates = []
        for _ in range(45):
            u, y = rng.uniform(-.78, 4.78), rng.uniform(117.4, 188.8)
            distances = []
            for h in hosts:
                p = board_point(h, u, y)
                if min(clearances(h, p)) < MARGIN:
                    break
                neighbors = list(h['originals']) + [board_point(h, a, b) for a,b in stars]
                distances.append(min(math.dist(p, other) for other in neighbors))
            if len(distances) == len(hosts) and min(distances) >= 4.0:
                candidates.append((min(distances), u, y))
        if candidates:
            _, u, y = max(candidates)
            stars.append((u, y))

    result = {}
    for h in hosts:
        mapped = {name: [board_point(h, u, y) for u,y in points]
                  for name,points in [('grid', grid), ('weave', weave), ('stars', stars)]}
        mapped['triads'] = [(round(x+side*4.65, 3), round(y+1.85, 3))
                            for x,y in h['keys'] for side in (-1, 1)]
        qa = {}
        for name, pts in mapped.items():
            min_obstacle = min(min(clearances(h, p)) for p in pts)
            # Include both footprints for rectangular pixel-to-pixel clearance.
            min_pair = min(max(abs(x-xx),abs(y-yy))-2*h['half']
                           for i,(x,y) in enumerate(pts) for xx,yy in pts[:i]+h['originals'])
            assert min(min_obstacle, min_pair) >= MARGIN, (h['size'], name, min_obstacle, min_pair)
            qa[name] = {'added':len(pts), 'minimum_checked_clearance_mm':round(min(min_obstacle,min_pair),3)}
        result[h['size']] = dict(edges=h['edges'], keys=h['keys'], existing=h['originals'],
                                 accessory_low_edge_y_mm=round(h['visible'],3), layouts=mapped, checks=qa)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revisions', type=Path, help='hardware/rev-4 directory')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    result = placements([host(args.revisions, s) for s in SIZES])
    args.out.write_text(json.dumps(result, indent=1, allow_nan=False)+'\n')
    for s, data in result.items():
        print(s, data['edges'], 'Accessory edge', data['accessory_low_edge_y_mm'], data['checks'])
