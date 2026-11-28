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
R7=HERE.parent/'s31-r7'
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
    assert added=={'J801','U801','C801','C802','J802','U802','C803','C804'}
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
    # Expected package pad numbers are independent of the schematic generator.
    definitions={'A':('J801','U801','C801','C802',[8,9,10,11,40,41,42,43],[6,7,8,9,49,52,53,54]),
                 'B':('J802','U802','C803','C804',[12,13,14,15,46,47,44,45],[11,12,13,14,57,58,55,56])}
    power_inputs=[('C1',1)]
    grounds=[('C1',2)]
    signal_nets=set()
    reports={}
    panel=json.loads((R5/'source/panel-envelopes-r5.json').read_text())[size]
    top=192-panel['board_height'];cy=top+panel['board_width']/2
    gps=fp['U701']
    rf=list(gps.Zones())[0].Outline().COutline(0)
    outline=[rf.CPoint(i) for i in range(rf.PointCount())]
    rfrect=(min(v.x for v in outline)/1e6,min(v.y for v in outline)/1e6,
            max(v.x for v in outline)/1e6,max(v.y for v in outline)/1e6)
    meshes=[]
    dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')])
    for part in ('lcd-carrier','squiggle-accessory'):
        raw=(R6/'source'/f'LAB-S31-{size}-{part}-installed-r6.stl').read_bytes()
        triangles=np.frombuffer(raw,offset=84,dtype=dtype)['vertices']
        assert len(triangles)==int.from_bytes(raw[80:84],'little')
        meshes.append((part,triangles.min(axis=1),triangles.max(axis=1)))
    def connected(group):
        start=terminal(*group[0])
        for pin in group[1:]:
            finish=terminal(*pin)
            assert start[0]==finish[0] and joined(start,finish),(start,finish)
    corridors=[]
    for letter,(j,u,ci,co,gpset,pins) in definitions.items():
        for i,(gp,diepad) in enumerate(zip(gpset,pins)):
            a=terminal(j,i+2);b=terminal('U2',diepad)
            assert a[0]==b[0]==f'EXP_GP{gp}' and joined(a,b),(a,b)
            assert f'GPIO{gp}' in fp['U2'].FindPadByNumber(str(diepad)).GetPinFunction()
            assert a[0] not in signal_nets
            signal_nets.add(a[0])
        assert terminal(j,10)[0]==f'EXP_{letter}_3V3'
        connected([(j,10),(u,6),(co,1)])
        power_inputs.extend([(u,1),(u,3),(u,5),(ci,1)])
        grounds.extend([(j,1),(u,2),(ci,2),(co,2)])
        f=fp[j];center=f.GetPosition().x/1e6
        assert f.IsFlipped() and math.isclose(center,125 if letter=='A' else 77)
        assert f.FindPadByNumber('MP').GetPosition().y<f.FindPadByNumber('1').GetPosition().y
        sweep=(center-6.75,top-15,center+6.75,top+4.25)
        corridors.append(sweep)
        gap,nearest=min((distance(sweep,rect(o)),r) for r,o in fp.items() if o.IsFlipped() and j!=r)
        assert gap>0 and distance(sweep,rfrect)>0
        for box in (sweep,rect(f)):
            x0,y0,x1,y1=box
            lo=(x0-101,cy-y1,-3.45);hi=(x1-101,cy-y0,0)
            for part,lows,highs in meshes:
                assert not np.any(np.all(highs>=lo,axis=1)&np.all(lows<=hi,axis=1)),(size,j,part)
        reports[letter]=dict(gpios_in_cable_order=gpset,copper_paths_verified=len(pins),
                            protected_rail=terminal(j,10)[0],plug_to_nearest_rear_footprint_mm=round(gap,3),
                            nearest_ref=nearest,plug_to_gps_keepout_mm=round(distance(sweep,rfrect),3),
                            socket_mouth_inset_mm=round(f.GetPosition().y/1e6-2.575-top,3))
    connected(power_inputs);connected(grounds)
    assert terminal('U801',1)[0]=='3V3' and terminal('J801',1)[0]=='GND'
    assert len(signal_nets)==16 and distance(*corridors)==34.5
    previous=k.LoadBoard(str(next((R7/size).glob('*.kicad_pcb'))))
    assert pose(fp['J801'])==pose(previous.FindFootprintByReference('J801'))
    drc=json.loads((HERE/'validation'/f'DRC-{size}-r8.json').read_text())
    baseline=json.loads((R7/'validation'/f'DRC-{size}-r7.json').read_text())
    erc=json.loads((HERE/'validation'/f'ERC-{size}-r8.json').read_text())
    assert not (drc['violations'] or drc['schematic_parity'] or any(s['violations'] for s in erc['sheets']))
    return dict(ports=reports,independent_signals_verified=16,protected_power_and_common_ground_continuity=True,
                socket_center_spacing_mm=48,plug_corridor_width_mm=13.5,straight_approach_mm=15,
                between_plug_corridors_mm=distance(*corridors),carrier_and_trim_interference=False,
                preserved_original_footprints=len(oldfp),edge_geometry_preserved=True,
                erc_violations=0,drc_geometry_violations=0,schematic_parity_issues=0,
                reported_unconnected_items_r7=len(baseline['unconnected_items']),
                reported_unconnected_items_r8=len(drc['unconnected_items']))

if __name__=='__main__':
    report={s:check(s) for s in ('34','40')}
    (HERE/'validation/port-fit-and-continuity-r8.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
