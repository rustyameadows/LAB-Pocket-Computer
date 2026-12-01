"""Audit the saved PCB against the five-by-six fit model and report open pad islands.

Run with KiCad's Python interpreter, followed by the PCB and output JSON paths.
"""
import sys, pathlib,json,collections,math,xml.etree.ElementTree as ET
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
p=pathlib.Path(sys.argv[1]);b=k.LoadBoard(str(p));b.BuildConnectivity();c=b.GetConnectivity()
F={f.GetReference():f for f in b.GetFootprints()}
def pid(obj):return obj.m_Uuid.AsString()
def pp(r,n):return F[r].FindPadByNumber(str(n))
def conn(a,z):
 return a.GetNetCode()==z.GetNetCode() and any(pid(it)==pid(z) for it in c.GetConnectedItems(a))
def sw(i):return 'SW'+str(i if i<=20 else i+1)
def diode(i):return 'D'+str(i if i<17 else i+1 if i<=20 else i+80)
def led(i):return 'LED'+str(i+12)
base=pathlib.Path(__file__).resolve().parents[2] / 'main-40-solid-posts-r4'
positions=json.loads((base/'print/6x5-front-fit-r1/geometry-r1.json').read_text())['centers_xy_from_front_lower_left_mm']
rows=[]
for i in range(1,31):
 row,col=divmod(i-1,6)
 ds,ss=diode(i),sw(i)
 ip=pp('U4',[4,5,6,7,20][row]);op=pp('U4',[13,14,15,16,17,19][col])
 a=pp(ds,2);zz=pp(ds,1);sp=pp(ss,1);sq=pp(ss,2)
 assert sp.GetNetname()==a.GetNetname() and zz.GetNetname()==ip.GetNetname()==f'KEY_R{row}' and sq.GetNetname()==op.GetNetname()==f'KEY_C{col}'
 x,y=positions[i-1];fx,fy=[z/1e6 for z in F[ss].GetPosition()];assert math.dist((fx,fy),(61+x,192-y))<1e-5
 parts={'switch_to_diode':conn(a,sp),'diode_to_row_driver':conn(zz,ip),'switch_to_column_input':conn(sq,op),'column_to_pullup':conn(sq,pp(['R1','R2','R3','R4','R29','R201'][col],2))}
 rows.append({'key':i,'switch':ss,'diode':ds,'row':row,'column':col,'switch_path_complete':all(parts.values()),**parts})
nets=collections.defaultdict(list)
for f in F.values():
 for pad in f.Pads():
  if pad.GetNetCode()>0:nets[pad.GetNetname()].append(pad)
openpads={}
for n,pads in nets.items():
 if len(pads)<2:continue
 todo={pid(p):p for p in pads};islands=[]
 while todo:
  key,pad=next(iter(todo.items())); group={pid(q) for q in c.GetConnectedItems(pad) if isinstance(q,k.PAD)}|{key}
  islands.append([q.GetParentFootprint().GetReference()+'.'+q.GetNumber() for u,q in todo.items() if u in group])
  for u in group:todo.pop(u,None)
 if len(islands)>1:openpads[n]=islands
body={}
for r in ['Y2','R63','C112','C113','U2']:
 f=F[r];ls=k.LSET();ls.AddLayer(k.F_Fab);box=f.GetLayerBoundingBox(ls);body[r]=round(109.80-box.GetBottom()/1e6,3)
j={'layers':b.GetCopperLayerCount(),'footprints':len(F),'opens':c.GetUnconnectedCount(False),'nets_with_disconnected_pads':len(openpads),'open_pad_islands':openpads,'complete_keys':sum(row['switch_path_complete'] for row in rows),'keys':rows,'complete_LED_data_links_of_29':sum(conn(pp(led(i),4),pp(led(i+1),2)) for i in range(1,30)),'open_led_links':[i for i in range(1,30) if not conn(pp(led(i),4),pp(led(i+1),2))],'panel_bottom_margin_mm':body}
pathlib.Path(sys.argv[2]).write_text(json.dumps(j,indent=2));print({kk:vv for kk,vv in j.items() if kk not in ('open_pad_islands','keys')});print('key opens',[r['key'] for r in rows if not r['switch_path_complete']])
