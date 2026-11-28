"""Verify both saved placement boards against R2 and the exported electrical nets."""
from pathlib import Path
from xml.etree import ElementTree as ET
import math
import argparse
import json
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
def xy(p):return (p.x/1e6,p.y/1e6)
def box(f):
    bb=f.GetBoundingBox(False,False) if isinstance(f,k.FOOTPRINT) else f.GetBoundingBox()
    return (*xy(bb.GetOrigin()),*xy(bb.GetEnd()))
def pose(f):return (xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer())
def intersects(a,b):
    return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]
def near(a,b):assert abs(a-b)<.002,(a,b)
def netpins(xml):
    return {(node.get('ref'),node.get('pin')):net.get('name') for net in ET.parse(xml).findall('nets/net') for node in net.findall('node')}
def test(r2,dest,size,oldnet,newnet):
    b2=k.LoadBoard(str(next((r2/size).glob('*.kicad_pcb'))));b=k.LoadBoard(str(next((dest/size).glob('*.kicad_pcb'))))
    old={f.GetReference():f for f in b2.GetFootprints()};fps={f.GetReference():f for f in b.GetFootprints()}
    newpins=netpins(newnet);oldpins=netpins(oldnet)
    for key,name in oldpins.items():
        if key not in [('U2','1'),('U2','2')]:assert newpins[key]==name,key
    assert newpins['U2','1']==newpins['R702','1']=='RP_TX_TO_GPS'
    assert newpins['U2','2']==newpins['U701','25']=='GPS_TX_TO_RP'
    assert newpins['U701','26']==newpins['R702','2']==newpins['R703','1']=='GPS_RX_2V8'
    assert newpins['U701','16']==newpins['R701','1'] and newpins['U701','17']==newpins['R701','2']
    for i in (8,9):assert newpins['U701',str(i)]=='3V3'
    for i in (4,5,10,11,12,13,14,15,18,19,21,22,27,31):assert newpins['U701',str(i)]=='GND'
    b.BuildConnectivity();cn=b.GetConnectivity();cn.RecalculateRatsnest()
    for n,i in [('16','1'),('17','2')]:
        pad=fps['U701'].FindPadByNumber(n);link=fps['R701'].FindPadByNumber(i)
        tracks=[t for t in b.GetTracks() if t.GetNetname()==pad.GetNetname() and t.GetLayer()==k.B_Cu]
        assert len(tracks)==2 and pad.GetNetname()==link.GetNetname()
        ends=[xy(pt) for t in tracks for pt in (t.GetStart(),t.GetEnd())]
        assert ends.count(xy(pad.GetPosition()))==1 and ends.count(xy(link.GetPosition()))==1 and len(set(ends))==3
    panel=json.loads((dest/'source/panel-envelopes-r3.json').read_text())[size]
    w,h=panel['board_width'],panel['board_height'];left=101-w/2;top=192-h
    def edges(board):return {s.m_Uuid.AsString():(s, s.GetShapeStr(),xy(s.GetStart()),xy(s.GetEnd()),xy(s.GetCenter())) for s in board.GetDrawings() if isinstance(s,k.PCB_SHAPE) and s.GetLayer()==k.Edge_Cuts}
    before,after=edges(b2),edges(b);common=set(before)&set(after)
    assert len(common)==8 and len(after)==12 and len(before)==12
    for uid in common:assert before[uid][1:]==after[uid][1:]
    def slot_geometry(items):
        pts=[p for s in items for p in (xy(s.GetStart()),xy(s.GetEnd()))]
        # Front-view extents of the two semicircular ends include their outermost quadrants.
        boxes=[box(s) for s in items];return (min(bb[0] for bb in boxes)+.025,min(bb[1] for bb in boxes)+.025,
                                              max(bb[2] for bb in boxes)-.025,max(bb[3] for bb in boxes)-.025)
    os=slot_geometry([before[k][0] for k in before.keys()-common]);ss=slot_geometry([after[k][0] for k in after.keys()-common])
    sx,sy=(ss[0]+ss[2])/2,(ss[1]+ss[3])/2;near(ss[2]-ss[0],4);near(ss[3]-ss[1],14)
    fixed=['J1','J3','J4','J5','J6','J601','SW21']+['MK'+str(i) for i in range(1,5)]+['SW'+str(i) for i in range(1,21)]+['LED'+str(i) for i in range(1,33)]+['C'+str(i) for i in range(21,41)]
    for ref in fixed:assert pose(fps[ref])==pose(old[ref]),ref
    def legends(board):return {(i.GetText(),xy(i.GetPosition())) for i in board.GetDrawings() if isinstance(i,k.PCB_TEXT) and i.GetText().isdecimal()}
    assert len(legends(b))==20 and legends(b)==legends(b2)
    def drills(board):return sorted((xy(p.GetPosition()),xy(p.GetDrillSize())) for f in board.GetFootprints() for p in f.Pads() if p.GetDrillSize().x)
    assert drills(b)==drills(b2)
    def zone(board,prefix):return box(next(z for z in board.Zones() if z.GetZoneName().startswith(prefix)))
    pack=zone(b,'Jauch');assert pack==zone(b2,'Jauch')
    lens=zone(b,'Seeed optical');cx=(lens[0]+lens[2])/2;cy=(lens[1]+lens[3])/2
    ox=101-panel['width']/2+panel['active_left']+panel['active']/2
    oy=top+panel['screen_pad']+panel['active_top']+panel['active']/2
    near(cx,ox);near(cy,oy);near(cy,sy)
    mouth=xy(fps['J501'].GetPosition())[0]+5.7
    developed=(sx-2-cx)+(sx-2-mouth)+math.pi*1.5;near(developed,63.45)
    gps=fps['U701'];near(xy(gps.GetPosition())[0],101);assert gps.IsFlipped()
    keep=list(gps.Zones())[0];rf=box(keep)
    assert all([keep.GetDoNotAllowTracks(),keep.GetDoNotAllowVias(),keep.GetDoNotAllowPads(),keep.GetDoNotAllowZoneFills()])
    for layer in b.GetEnabledLayers().CuStack():assert keep.GetLayerSet().Contains(layer)
    assert all(not intersects(rf,box(f)) for ref,f in fps.items() if ref!='U701')
    for f in fps.values():
        if f.IsFlipped():assert not intersects(box(f),pack),f.GetReference()
    for ref in ('LS1','LS2'):near(xy(fps[ref].GetPosition())[1]-xy(old[ref].GetPosition())[1],2.5)
    supports=['D'+str(i) for i in (*range(1,17),18,19,20,21)]+['TP'+str(i) for i in (*range(1,6),*range(401,407))]+['C9','R16','C10','R17','U12','C41','R30','R31','R32','R33','R34']
    for ref in supports:
        f=fps[ref];bb=box(f);assert f.IsFlipped() and (bb[2]<pack[0] or bb[0]>pack[2]) and bb[1]>pack[1] and bb[3]<pack[3]+1.5,ref
    inset=rf[1]-top;overlap=max(0,rf[3]-(top+panel['screen_pad']))
    print(f'{size}: board {w:.3f} x {h:.3f} mm. All eight outer outline primitives, front controls and legends, both cards, all original drills, battery and USB match R2.')
    print(f'  Slot {sx:.3f}, {sy:.3f} mm in KiCad front-view coordinates. Center lowered {sy-(os[1]+os[3])/2:.3f} mm. Clear opening 4 x 14 mm; camera axis {cx:.3f}, {cy:.3f}; model flex length {developed:.3f} mm.')
    print(f'  GPS centered at X=101, physical top edge {xy(gps.GetPosition())[1]-7-top:.2f} mm from outline. Antenna copper exclusion begins {inset:.2f} mm from outline; LCD glass overlaps its Y extent by {overlap:.2f} mm including the KiCad clearance tab. Metal extent and Z spacing require a physical test.')
    print(f'  All {len(supports)} named support footprints are in the rear side strips. All old nets match except the two assigned RP UART pins. Both RF link traces connect. Native connectivity reports {cn.GetUnconnectedCount(False)} remaining connections.')
    return {key:val for key,val in newpins.items() if not val.startswith('unconnected-')}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('r2','dest','old34','new34','old40','new40'):parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    assert test(a.r2,a.dest,'34',a.old34,a.new34)==test(a.r2,a.dest,'40',a.old40,a.new40)
    print('The populated electrical nets agree between variants.')
