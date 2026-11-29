"""Move only service parts and front circuits hidden by the display; preserve the locked host."""
from pathlib import Path
import argparse, json, math, pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description="Recreate the historical placement seed in a new, empty directory.")
parser.add_argument('scratch_directory',type=Path)
scratch=parser.parse_args().scratch_directory
scratch.mkdir(parents=True,exist_ok=False)
destination=scratch/'LAB-40-placement-seed.kicad_pcb'
source=next((root.parent/'battery-shell-r1/electrical/40').glob('*.kicad_pcb'))
board=k.LoadBoard(str(source)); footprints={f.GetReference():f for f in board.GetFootprints()}
def point(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def mm(pos):return [round(x/1e6,5) for x in pos]
def box(r):return [v/1e6 for v in (r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom())]
def intersects(a,b,gap=.2):return a[0]<b[2]+gap and a[2]>b[0]-gap and a[1]<b[3]+gap and a[3]>b[1]-gap
moves={}
def place(ref,x,y,angle=None):
 f=footprints[ref]; orig=mm(f.GetPosition());deg=f.GetOrientationDegrees()
 f.SetPosition(point(x,y))
 if angle is not None:f.SetOrientationDegrees(angle)
 moves[ref]={'from':orig,'to':[x,y],'rotation':[deg,f.GetOrientationDegrees()],'layer':f.GetLayerName()}
# Twenty key steering diodes in four aligned banks in the space between both speakers.
keys=sorted([n for n,f in footprints.items() if f.GetValue()=='BAS316'],key=lambda n:int(n[1:]))
assert len(keys)==20
for i,ref in enumerate(keys):place(ref,[94.65,98.85,103.15,107.35][i//5],47.5+2.05*(i%5),0)
# Keep four microphone terminations at their respective devices. Keep temperature
# sense dividers and the lower test connector/power circuitry away from RF.
# Bring quartz, NOR termination and local bypass components to the actual CPU pads.
groups=[
 ('L1',(89.2,94.7)),('C47',(83.4,94.7)),('R42',(84.5,97.2)),('R43',(83.8,96.8)),
 ('C604',(113.1,96.8)),('R601',(112.0,93.7)),('C602',(112.4,96.2)),('L601',(115.9,95.3)),('D601',(115.1,93.4)),('C603',(115.2,92.9)),
 ('Y2',(118.5,110)),('R63',(120,108.6)),('C112',(116.4,109)),('C113',(120.2,108.1)),
 ('L4',(122.8,96.8)),('C110',(122.6,96.4)),('R61',(122.5,95.7)),
 ('C426',(74.6,41.1)),('L403',(73.6,40.6)),('C427',(72.4,41.0)),('R416',(71.4,40.6)),('L406',(70.4,41.0)),
 ('Y1',(74.5,36.5)),('L402',(76.8,38.85)),('C422',(72.8,36.7)),('C423',(76.4,36.6)),
 ('U9',(88.5,53.2)),('R414',(85.5,47.7)),('R415',(86.7,47.6)),('R413',(84.0,50.1)),('R412',(82.6,50.4)),('R411',(81.9,51.4)),('R410',(80.9,52.5)),
 ('C413',(80.0,50.0)),('C414',(81.5,50.0)),('C415',(78.5,50.1)),('C416',(80.6,51.2)),('C417',(78.9,51.5)),
 ('C418',(82.3,38.75)),('C410',(74.8,42.2)),('L401',(72.8,42.4)),
 ('C401',(74.2,44.7)),('C402',(84.9,45)),('C403',(82.4,39.1)),('C404',(85.3,43.4)),('C405',(78.2,38.8)),('C406',(74.3,45.4)),('C407',(84.9,46.6)),('C409',(73.9,44.2)),('C411',(79.4,38.0)),('C412',(77.8,39)),('C419',(82.9,50.6)),('C164',(76.1,50.2)),('R404',(90.2,54.0))]
mobile={ref for ref,_ in groups}
occupied=[box(f.GetBoundingBox(False,False)) for n,f in footprints.items() if n not in mobile and f.GetLayer()==k.F_Cu]
# Preserve existing access vias and the acoustic through-hole in the front component envelope.
for t in board.GetTracks():
 if isinstance(t,k.PCB_VIA):occupied.append(box(t.GetBoundingBox()))
for d in board.GetDrawings():
 if d.GetLayer()==k.Edge_Cuts and isinstance(d,k.PCB_SHAPE) and d.GetShape()==k.SHAPE_T_CIRCLE:
  bb=box(d.GetBoundingBox());occupied.append([bb[0]-.5,bb[1]-.5,bb[2]+.5,bb[3]+.5])
for z in board.Zones():
 if z.IsOnLayer(k.F_Cu) and z.GetDoNotAllowFootprints():occupied.append(box(z.GetBoundingBox()))
# Existing support feet and hidden carrier rail with a conservative lateral mechanical envelope.
occupied.extend([[65.0,32.2,71.0,35.8],[134.8,85,137.2,91],[65,103.8,71,108.2]])
for ref,(tx,ty) in groups:
 f=footprints[ref]; old=mm(f.GetPosition());ang=f.GetOrientationDegrees();options=[]
 for a in (ang,ang+90,ang+180,ang+270):
  f.SetOrientationDegrees(a);a_box=box(f.GetBoundingBox(False,False))
  rel=[v-old[j%2] for j,v in enumerate(a_box)]
  for ix in range(-41,42):
   for iy in range(-41,42):
    x,y=tx+ix*.4,ty+iy*.4
    bb=[v+(x if j%2==0 else y) for j,v in enumerate(rel)]
    if bb[0]<65 or bb[1]<35.9 or bb[2]>137 or bb[3]>108:continue
    if any(intersects(bb,o,.13) for o in occupied):continue
    options.append((ix*ix+iy*iy+(a!=ang)*.03,x,y,a,bb))
 f.SetOrientationDegrees(ang)
 if not options:raise ValueError(ref)
 _,x,y,a,bb=min(options,key=lambda item:item[0]);place(ref,round(x,4),round(y,4),a);occupied.append(bb)
# For moved parts remove any old stub at its old pad, preserving pre-existing
# port breakouts and power socket routes everywhere else.
old_board=k.LoadBoard(str(source))
starts=set()
for ref in moves:
 for p in old_board.FindFootprintByReference(ref).Pads():
  starts.add((p.GetNetname(),tuple(p.GetPosition())))
for t in list(board.GetTracks()):
 if (not isinstance(t,k.PCB_VIA) and t.GetLayer() in (k.In1_Cu,k.In6_Cu)) or (t.GetNetname(),tuple(t.GetStart())) in starts or (t.GetNetname(),tuple(t.GetEnd())) in starts:board.Delete(t)
# True continuous reference sheets next to both component sides.
for layer,name in ((k.In1_Cu,'Front signal return'),(k.In6_Cu,'Rear signal return'),(k.In3_Cu,'3V3 distribution'),(k.In4_Cu,'LED 5V distribution')):
 z=k.ZONE(board);z.SetLayer(layer);z.SetZoneName(name);z.SetNet(board.FindNet({k.In3_Cu:'3V3',k.In4_Cu:'LED_5V_SW'}.get(layer,'GND')))
 z.SetLocalClearance(k.FromMM(.20));z.SetMinThickness(k.FromMM(.15));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
 z.Outline().NewOutline()
 for x,y in [(60,27),(142,27),(142,193),(60,193)]:z.Outline().Append(point(x,y))
 board.Add(z)
k.ZONE_FILLER(board).Fill(board.Zones());k.SaveBoard(str(destination),board)
(scratch/'placement-changes-r1.json').write_text(json.dumps(moves,indent=2)+'\n')
