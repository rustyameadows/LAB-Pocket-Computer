"""Measure connected pad-to-pad USB paths, including distance through plated vias."""
import collections
import heapq
import json
import math
import re
from pathlib import Path
import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
path=next((root/'40').glob('*.kicad_pcb'))
board=k.LoadBoard(str(path))
stack=path.read_text().split('(stackup',1)[1].split('(copper_finish',1)[0]
layers=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.In5_Cu,k.In6_Cu,k.B_Cu]
thickness=[float(th) for name,th in re.findall(r'\(layer "([^"]+)"\s*\(type "[^"]+"\)\s*\(thickness ([\d.]+)\)',stack) if name.endswith('.Cu') or name.startswith('dielectric')]
assert len(thickness)==15
depths=[(thickness[2*i]+thickness[2*i+2])/2+thickness[2*i+1] for i in range(7)]
def node(pt,layer):
    return (round(k.ToMM(pt.x),4),round(k.ToMM(pt.y),4),layer)
def length(net,controller_pin,connector_pin):
    graph=collections.defaultdict(list)
    def join(a,b,d):
        graph[a].append((b,d));graph[b].append((a,d))
    for t in board.GetTracks():
        if t.GetNetname()!=net:continue
        if isinstance(t,k.PCB_VIA):
            for i,d in enumerate(depths):
                join(node(t.GetPosition(),layers[i]),node(t.GetPosition(),layers[i+1]),d)
        else:
            join(node(t.GetStart(),t.GetLayer()),node(t.GetEnd(),t.GetLayer()),k.ToMM(t.GetLength()))
    ends=[]
    for r,pn in [('U1',controller_pin),('J1',connector_pin)]:
        f=board.FindFootprintByReference(r);pad=f.FindPadByNumber(pn);n=node(pad.GetPosition(),f.GetLayer());ends.append(n)
        for pt in list(graph):
            if pt[2]==n[2] and pt!=n and pad.HitTest(k.VECTOR2I(k.FromMM(pt[0]),k.FromMM(pt[1]))):join(n,pt,math.dist(pt[:2],n[:2]))
    queue=[(0,ends[0])];dist={ends[0]:0}
    while queue:
        d,vert=heapq.heappop(queue)
        if vert==ends[1]:return round(d,4)
        if d!=dist[vert]:continue
        for nxt,cost in graph[vert]:
            if d+cost<dist.get(nxt,math.inf):
                dist[nxt]=d+cost;heapq.heappush(queue,(d+cost,nxt))
    raise ValueError((net,connector_pin,'no measured path'))
res={}
for side in ('A','B'):
    plus=length('USB_D_P','44',side+'6');minus=length('USB_D_N','45',side+'7')
    assert abs(plus-minus)<.05
    res[side]={'D+_mm':plus,'D-_mm':minus,'skew_mm':round(abs(plus-minus),4)}
(root/'validation/USB-paths-r1.json').write_text(json.dumps(res,indent=2)+'\n')
