"""Check continuity from real copper, inherited geometry, and the mated cable insertion corridor."""
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np
import pcbnew as k

HERE=Path(__file__).resolve().parents[1]
R5=HERE.parent/'s31-r5'
R6=HERE.parent/'s31-r6'
k.SwigPyIterator.next=k.SwigPyIterator.__next__

def xy(p):
    return p.x,p.y

def rect(f):
    b=f.GetBoundingBox(False,False)
    return tuple(k.ToMM(v) for v in (b.GetLeft(),b.GetTop(),b.GetRight(),b.GetBottom()))

def distance(a,b):
    dx=max(0,a[0]-b[2],b[0]-a[2]);dy=max(0,a[1]-b[3],b[1]-a[3])
    return math.hypot(dx,dy)

def check(size):
    board=k.LoadBoard(str(next((HERE/size).glob('*.kicad_pcb'))))
    old=k.LoadBoard(str(next((R5/size).glob('*.kicad_pcb'))))
    fp={f.GetReference():f for f in board.GetFootprints()}
    oldfp={f.GetReference():f for f in old.GetFootprints()}
    added=set(fp)-set(oldfp)
    assert added=={'J801','U801','C801','C802'}
    def pose(f):return xy(f.GetPosition()), f.GetLayer(),f.GetOrientationDegrees()
    assert all(pose(fp[r])==pose(f) for r,f in oldfp.items())
    def edges(b):
        return sorted((i.m_Uuid.AsString(),str(i.GetShape()),xy(i.GetStart()),xy(i.GetEnd())) for i in b.GetDrawings() if i.GetLayer()==k.Edge_Cuts)
    assert edges(board)==edges(old)

    # Flood endpoints on real tracks. Opposite layers only connect through a via.
    graph=defaultdict(set)
    def edge(p,q):graph[p].add(q);graph[q].add(p)
    def node(net,layer,position):return (net,layer,*xy(position))
    for t in board.GetTracks():
        if isinstance(t,k.PCB_VIA):
            layers=tuple(t.GetLayerSet().CuStack())
            nodes=[node(t.GetNetname(),layer,t.GetPosition()) for layer in layers]
            for p in nodes[1:]:edge(nodes[0],p)
        else:
            edge(node(t.GetNetname(),t.GetLayer(),t.GetStart()),node(t.GetNetname(),t.GetLayer(),t.GetEnd()))
    def terminal(ref,pin):
        pad=fp[ref].FindPadByNumber(str(pin))
        return node(pad.GetNetname(),fp[ref].GetLayer(),pad.GetPosition())
    def joined(p,q):
        visited={p};pending=[p]
        while pending:
            for n in graph[pending.pop()]-visited:
                visited.add(n);pending.append(n)
        return q in visited
    for i,diepad in enumerate([49,52,53,54,55,56,57,58]):
        a=terminal('J801',i+2);b=terminal('U2',diepad)
        assert a[0]==b[0]==f'EXP_GP{40+i}' and joined(a,b),(a,b)
    groups=[[('J801',1),('C1',2),('U801',2),('C801',2),('C802',2)],
            [('U801',1),('U801',3),('U801',5),('C801',1),('C1',1)],
            [('J801',10),('U801',6),('C802',1)]]
    for group in groups:
        start=terminal(*group[0])
        for pin in group[1:]:
            finish=terminal(*pin)
            assert start[0]==finish[0] and joined(start,finish),(start,finish)

    panel=json.loads((R5/'source/panel-envelopes-r5.json').read_text())[size]
    top=192-panel['board_height'];cy=top+panel['board_width']/2
    socket=fp['J801'];center=socket.GetPosition().x/1e6
    # The tabbed SHR-10V-S housing is 13 mm wide. Pad the body and allow 15 mm
    # beyond the edge for the incoming straight harness, plus the depth of the socket.
    sweep=(center-6.75,top-15,center+6.75,top+4.25)
    candidates=[(distance(sweep,rect(f)),r) for r,f in fp.items() if r!='J801' and f.IsFlipped()]
    mingap,nearest=min(candidates);assert mingap>0
    gps=fp['U701'];rf=list(gps.Zones())[0].Outline().COutline(0)
    outline=[rf.CPoint(i) for i in range(rf.PointCount())]
    rfrect=(min(v.x for v in outline)/1e6,min(v.y for v in outline)/1e6,
            max(v.x for v in outline)/1e6,max(v.y for v in outline)/1e6)
    assert distance(sweep,rfrect)>0
    # The negative-Z region includes the 2.9 mm housing, installed solder standoff,
    # and clearance for the cable. Compare with the installed (not print-oriented) meshes.
    x0,y0,x1,y1=sweep
    corridor=[(x0-101,cy-y1,-3.45),(x1-101,cy-y0,0.)]
    a,b,c,d=rect(socket)
    housing=[(a-101,cy-d,-3.45),(c-101,cy-b,0.)]
    stl_dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')])
    for part in ['lcd-carrier','squiggle-accessory']:
        raw=(R6/'source'/f'LAB-S31-{size}-{part}-installed-r6.stl').read_bytes()
        triangles=np.frombuffer(raw,offset=84,dtype=stl_dtype)['vertices']
        assert len(triangles)==int.from_bytes(raw[80:84],'little')
        low,high=triangles.min(axis=1),triangles.max(axis=1)
        # Prove separation using conservative per-triangle bounding boxes.
        # The corridor extends outside the device, so it cannot be enclosed by either solid.
        for lo,hi in (corridor,housing):
            assert not np.any(np.all(high>=lo,axis=1)&np.all(low<=hi,axis=1)),(size,part)
    # Measure the optional, unplaced second housing without modifying the design.
    # Reflection is around the x=101 mm board centre, for review only.
    mirror=lambda bb:(202-bb[2],bb[1],202-bb[0],bb[3])
    second_sweep=mirror(sweep)
    second_socket=mirror(rect(socket))
    second_existing=[(distance(second_sweep,rect(f)),r) for r,f in fp.items() if f.IsFlipped()]
    second_body_gap=min((distance(second_socket,rect(f)),r) for r,f in fp.items() if f.IsFlipped())
    mirror_envelopes=[]
    for box in (second_sweep,second_socket):
        a,b,c,d=box
        mirror_envelopes.append([(a-101,cy-d,-3.45),(c-101,cy-b,0)])
    for part in ('lcd-carrier','squiggle-accessory'):
        raw=(R6/'source'/f'LAB-S31-{size}-{part}-installed-r6.stl').read_bytes()
        triangles=np.frombuffer(raw,offset=84,dtype=stl_dtype)['vertices']
        lo,hi=triangles.min(axis=1),triangles.max(axis=1)
        for a,b in mirror_envelopes:
            assert not np.any(np.all(hi>=a,axis=1)&np.all(lo<=b,axis=1))
    copies=[]
    for r in ('U801','C801','C802'):
        rr=mirror(rect(fp[r]))
        for q,f in oldfp.items():
            if f.IsFlipped() and distance(rr,rect(f))==0:copies.append([r,q])
    second=dict(populated=False,center_spacing_mm=48,
                plug_to_nearest_populated_rear_footprint_mm=round(min(second_existing)[0],3),
                socket_to_nearest_populated_rear_footprint_mm=round(second_body_gap[0],3),
                plug_to_gnss_rule_area_mm=round(distance(second_sweep,rfrect),3),
                mirrored_support_bounding_box_conflicts=copies)
    drc=json.loads((HERE/'validation'/f'DRC-{size}-r7.json').read_text())
    baseline=json.loads((R5/'validation'/f'DRC-{size}-r5.json').read_text())
    erc=json.loads((HERE/'validation'/f'ERC-{size}-r7.json').read_text())
    assert not (drc['violations'] or drc['schematic_parity'] or any(s['violations'] for s in erc['sheets']))
    return dict(optional_second_socket_fit_study=second,gpio_copper_paths=8,protected_power_and_ground_continuity=True,
                earlier_component_placements_verified=len(oldfp),edge_geometry_verified=True,
                top_edge_y_mm=top,connector_center_x_mm=center,rear_view_offset_left_of_center_mm=center-101,
                socket_mouth_inset_mm=round(socket.GetPosition().y/1e6-2.575-top,3),
                plug_sweep_width_mm=13.5,straight_approach_outside_edge_mm=15,
                plug_sweep_to_nearest_other_rear_footprint_mm=round(mingap,3),nearest_rear_ref=nearest,
                plug_sweep_to_gps_keepout_mm=round(distance(sweep,rfrect),3),
                carrier_and_trim_intersection_mm3=0,erc_violations=0,drc_violations=0,schematic_parity_issues=0,
                r5_reported_unconnected_items=len(baseline['unconnected_items']),
                r7_reported_unconnected_items=len(drc['unconnected_items']))

if __name__=='__main__':
    report={s:check(s) for s in ('34','40')}
    (HERE/'validation/port-fit-and-continuity-r7.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
