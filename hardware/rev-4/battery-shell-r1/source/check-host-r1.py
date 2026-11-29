"""Check the power socket against Adafruit's actual copper and the Pocket charger."""
from pathlib import Path
from collections import defaultdict
import sys,json,xml.etree.ElementTree as ET,hashlib,runpy
import pcbnew as k
root=Path(__file__).resolve().parents[1]; donor=root.parent/'battery-cartridge-r4'
ref=Path(sys.argv[1])
eagle=ET.parse(ref)
p=next(p for p in eagle.findall('.//package') if p.get('name')=='JSTPH2_BATT')
pads={q.get('name'):(float(q.get('x')),float(q.get('y'))) for q in p.findall('smd')}
refs={a.get('pad'):net.get('name') for net in eagle.findall('.//signals/signal') for a in net.findall('contactref') if a.get('element')=='X1'}
# Sign of (direction from tails to mating mouth) cross (tail midpoint to pad).
# Coordinates must be right-handed, looking at the component side for BOTH libraries.
def handed(pins,body):
    x,y=[(pins[0][i]+pins[1][i])/2 for i in (0,1)]
    ax,ay=body[0]-x,body[1]-y
    return [1 if ax*(v-y)-ay*(u-x)>0 else -1 for u,v in pins]
es=handed([pads['1'],pads['2']],pads['NC1'])
lib=k.FootprintLoad('/usr/share/kicad/footprints/Connector_JST.pretty','JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal')
def topview(n):
    v=lib.FindPadByNumber(n).GetPosition();return (v.x/1e6,-v.y/1e6)
ks=handed([topview('1'),topview('2')],topview('MP'))
pinout={str(i+1):refs[str(es.index(sign)+1)] for i,sign in enumerate(ks)}
assert pinout=={'1':'VBAT','2':'GND'}
k.SwigPyIterator.next=k.SwigPyIterator.__next__
pcb=next((root/'electrical/40').glob('*.kicad_pcb'));b=k.LoadBoard(str(pcb))
netlist=runpy.run_path(str(root.parent/'battery-cartridge-r2/source/verify-system-v2.py'))['netlist'](pcb.with_suffix('.kicad_sch'))
edges=defaultdict(set)
def link(a,b):edges[a].add(b);edges[b].add(a)
for t in b.GetTracks():
    n=t.GetNetname()
    if isinstance(t,k.PCB_VIA):
        v=tuple(t.GetPosition());nodes=[(n,s,v) for s in t.GetLayerSet().CuStack()]
        for t in nodes[1:]:link(nodes[0],t)
    else:link((n,t.GetLayer(),tuple(t.GetStart())),(n,t.GetLayer(),tuple(t.GetEnd())))
groups={'PACK_POS':['J905.1','U11.2','U11.3','C20.1'],'GND':['J905.2','W906.1','U11.17','R26.2','C20.2'],'PACK_TS':['W905.1','U11.1'],'CHG_ISET':['R26.1','U11.16']}
for n,points in groups.items():
    nodes=[]
    for key in points:
        refdes,num=key.split('.');f=b.FindFootprintByReference(refdes);p=f.FindPadByNumber(num)
        assert netlist[key]==n==p.GetNetname(),key
        nodes.append((n,f.GetLayer(),tuple(p.GetPosition())))
    seen={nodes[0]};todo=list(seen)
    while todo:
        add=edges[todo.pop()]-seen;todo.extend(add);seen.update(add)
    assert all(p in seen for p in nodes),points
assert netlist['RT1.1']=='PACK_TS' and netlist['RT1.2']=='GND'
base=json.loads((donor/'studies/screen-posts-r1/checks/revised-r1.json').read_text())
new=json.loads((root/'validation/board-r1.json').read_text())
def issues(d):return sorted((v['type'],sorted(i['description'] for i in v['items'])) for v in d['violations'])
assert issues(base)==issues(new) and len(base['unconnected_items'])==len(new['unconnected_items'])
results={'reference_url':'https://github.com/adafruit/Adafruit-Feather-RP2040-PCB/blob/main/Adafruit%20Feather%20RP2040.brd',
 'reference_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'physical_pad_match':pinout,'charger_copper_verified':groups,'unconnected_whole_board':len(new['unconnected_items']),'inherited_carrier_errors':len(new['violations'])}
(root/'validation/interface-check-r1.json').write_text(json.dumps(results,indent=2)+'\n')
