"""Derive only the four-inch Pocket host from the checked V2 board and netlist."""
from pathlib import Path
import json,pcbnew as k,shutil
root=Path(__file__).resolve().parents[1]; prev=root.parent/'battery-cartridge-r2';size='40'
out=root/'electrical'/size;out.mkdir(parents=True,exist_ok=True)
data=json.loads((root/'source/placement-v3.json').read_text())
old='LAB-Pocket-S31-40-battery-v2';name=old[:-1]+'3'
for f in (prev/'electrical'/size).iterdir():
    if f.suffix not in ('.kicad_sch','.kicad_sym','.kicad_pro') and f.name not in ('fp-lib-table','sym-lib-table'):continue
    (out/f.name.replace('battery-v2','battery-v3')).write_text(f.read_text().replace('battery-v2','battery-v3').replace('Battery system V2','Battery system V3').replace('S31 battery V2','S31 battery V3'))
for fname in ['datasheets','libraries','LAB-Battery.pretty','LAB-Battery.3dshapes']:
    link=root/'electrical'/fname
    if not link.exists():link.symlink_to(Path('../../battery-cartridge-r2/electrical')/fname,target_is_directory=True)
b=k.LoadBoard(str(prev/'electrical'/size/(old+'.kicad_pcb')));k.SwigPyIterator.next=k.SwigPyIterator.__next__
def point(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
for ref,placement in data['placements'].items():
    f=b.FindFootprintByReference(ref);f.SetPosition(point(*placement[:2]))
    if len(placement)>2:f.SetOrientationDegrees(f.GetOrientationDegrees()+placement[2])
for ref in ('J901','J902','J903','J904'):
    f=b.FindFootprintByReference(ref);p=f.FindPadByNumber('1');x=p.GetPosition().x/1e6;n=p.GetNetname()
    oldtrack=next(t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.B_Cu and t.GetNetname()==n and (t.GetStart()==point(x,174.2) or t.GetEnd()==point(x,174.2)))
    w=oldtrack.GetWidth();b.Remove(oldtrack)
    gap={'J902':1.15,'J903':-1.15}.get(ref,0)
    points=[(x,162.7),(x+gap,164.1),(x+gap,172.2),(x,173.6),(x,176.15)]
    for a,c in zip(points,points[1:]):
        t=k.PCB_TRACK(b);t.SetStart(point(*a));t.SetEnd(point(*c));t.SetWidth(w);t.SetLayer(k.B_Cu);t.SetNet(p.GetNet());b.Add(t)
# The old bonded-pouch keepout now corresponds to the vacant center under the
# rigid cartridge. Keep the center vacant. Check the perimeter rail in the assembled CAD.
def front_rect(z,x0,y0,x1,y1):
    poly=z.Outline();poly.RemoveAllContours();poly.NewOutline()
    for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:poly.Append(point(x,y))
z=next(z for z in b.Zones() if z.GetZoneName().startswith('Jauch 246524 bonded'))
z.SetZoneName('V3 battery interior - vacant center');front_rect(z,71.25,92,130.75,160.25)
# Local doglegs around the relocated audio jack registration peg. Both existing
# port nets retain their original layers, endpoint vias and copper widths.
for n,start,turn,end,newx in [('EXP_GP12',(73.6,40.),(73.6,62.),(114.6,103.),75.8),
                            ('EXP_GP13',(74.4,40.8),(74.4,64.8),(114.6,105.),76.3)]:
    pieces=[t for t in b.GetTracks() if t.GetNetname()==n and not isinstance(t,k.PCB_VIA)
            and (t.GetStart()==point(*turn) or t.GetEnd()==point(*turn))]
    assert len(pieces)==2
    layer=pieces[0].GetLayer();width=pieces[0].GetWidth();net=pieces[0].GetNet()
    for t in pieces:b.Remove(t)
    path=[start,(start[0],56.2),(newx,56.2+newx-start[0]),(newx,turn[1]+newx-turn[0]),end]
    for a,c in zip(path,path[1:]):
        t=k.PCB_TRACK(b);t.SetStart(point(*a));t.SetEnd(point(*c));t.SetLayer(layer);t.SetWidth(width);t.SetNet(net);b.Add(t)
for item in b.GetDrawings():
    if isinstance(item,k.PCB_TEXT) and item.GetLayer()==k.B_SilkS and item.GetText() in ('INT','EXT'):
        pos=item.GetPosition();item.SetPosition(point(pos.x/1e6,174.25))
k.SaveBoard(str(out/(name+'.kicad_pcb')),b)
