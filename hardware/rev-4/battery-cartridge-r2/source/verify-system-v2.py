"""Verify contact mapping in schematic netlists, copper continuity and mounting datums on disk."""
from pathlib import Path
from collections import defaultdict,Counter
import pcbnew as k, json, subprocess, tempfile, xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1];dest=root/'electrical';out=root/'validation'
groups=[('J901.1','U11.2','U11.3','C20.1'),('J902.1','U11.1'),('J903.1','U11.17','C20.2','R26.2'),('J904.1','R901.2'),('R26.1','U11.16','R901.1')]
def point(v):return (v.x,v.y)
def netlist(path):
    with tempfile.TemporaryDirectory() as td:
        output=Path(td)/'nets.xml';subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(output),str(path)],check=True)
        tree=ET.parse(output)
        return {a.get('ref')+'.'+a.get('pin'):n.get('name') for n in tree.findall('.//nets/net') for a in n.findall('node') }
def check_drc(path):
    target=out/(path.stem+'-drc.json')
    subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-error','-o',str(target),str(path)],check=True,stdout=subprocess.DEVNULL)
    rpt=json.loads(target.read_text());assert not rpt['violations'],rpt['violations'];return len(rpt['unconnected_items'])
def run(bfile,host):
    b=k.LoadBoard(str(bfile));nl=netlist(bfile.with_suffix('.kicad_sch'));unrouted=check_drc(bfile)
    if not host:
        assert unrouted==0
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname():assert nl.get(f.GetReference()+'.'+p.GetNumber())==p.GetNetname(),(f.GetReference(),p.GetNumber(),p.GetNetname(),nl)
        return {'unconnected':0,'copper_errors':0,'schematic_pad_nets_match':True}
    fp={f.GetReference():f for f in b.GetFootprints()};assert 'J6' not in fp
    graph=defaultdict(set)
    def edge(a,c):graph[a].add(c);graph[c].add(a)
    for t in b.GetTracks():
        n=t.GetNetname()
        if isinstance(t,k.PCB_VIA):
            g=[(n,l,point(t.GetPosition())) for l in t.GetLayerSet().CuStack()]
            for v in g[1:]:edge(g[0],v)
        else:edge((n,t.GetLayer(),point(t.GetStart())),(n,t.GetLayer(),point(t.GetEnd())))
    for pins in groups:
        terms=[]
        for sp in pins:
            r,num=sp.split('.');p=fp[r].FindPadByNumber(num);assert nl[sp]==p.GetNetname()
            terms.append((p.GetNetname(),fp[r].GetLayer(),point(p.GetPosition())))
        seen={terms[0]};stack=list(seen)
        while stack:
            todo=graph[stack.pop()]-seen;seen.update(todo);stack.extend(todo)
        assert set(terms)<=seen,(pins,set(terms)-seen)
    for ref,pos in {'H901':(95,88.7),'H902':(101,180.5)}.items():
        f=fp[ref];assert point(f.GetPosition())==tuple(round(a*1e6) for a in pos) and f.GetLayer()==k.B_Cu
        assert all(p.GetDrillSize().x==0 for p in f.Pads())
    for i,x in enumerate((-4.8,-1.6,1.6,4.8)):
        f=fp['J'+str(901+i)];assert point(f.GetPosition())==(round((101-x)*1e6),174200000) and f.GetLayer()==k.B_Cu
    return {'copper_errors':0,'unconnected_whole_host':unrouted,'verified_routed_nodes':groups,'standoffs_surface_only':True,'contact_centers_match_tray':True}
if __name__=='__main__':
    result={};k.SwigPyIterator.next=k.SwigPyIterator.__next__
    for pcb in sorted(dest.rglob('*v2.kicad_pcb')):result[pcb.stem]=run(pcb,pcb.parent.name in ('34','40'))
    (out/'system-check-v2.json').write_text(json.dumps(result,indent=2)+'\n')
