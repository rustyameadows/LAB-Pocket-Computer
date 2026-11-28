"""Build both R3 placement boards directly from the saved R2 boards and the R3 XML netlists."""
import argparse
import json
import math
import runpy
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew as k

k.SwigPyIterator.next=k.SwigPyIterator.__next__
def point(p):return k.ToMM(p.x),k.ToMM(p.y)
def vec(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def bounds(item):
    bb=item.GetBoundingBox(False,False) if isinstance(item,k.FOOTPRINT) else item.GetBoundingBox()
    return (*point(bb.GetOrigin()),*point(bb.GetEnd()))
def hits(a,b,gap=.25):
    return a[0]<b[2]+gap and a[2]>b[0]-gap and a[1]<b[3]+gap and a[3]>b[1]-gap
def copper(board,start,end,net):
    line=k.PCB_TRACK(board);line.SetStart(start);line.SetEnd(end);line.SetLayer(k.B_Cu)
    line.SetWidth(k.FromMM(.22));line.SetNet(net);board.Add(line)

def build(r2,dest,size,xml):
    util=runpy.run_path(str(r2/'source/build-placement-r2.py'))
    b=k.LoadBoard(str(next((r2/size).glob('*.kicad_pcb'))))
    fps={f.GetReference():f for f in b.GetFootprints()};netlist=ET.parse(xml)
    panel=json.loads((dest/'source/panel-envelopes-r3.json').read_text())[size]
    left=101-panel['board_width']/2;right=202-left;top=192-panel['board_height']
    px=101-panel['width']/2;py=top+panel['screen_pad']
    cx=px+panel['active_left']+panel['active']/2;cy=py+panel['active_top']+panel['active']/2
    slot_x=128.8 if size=='34' else 132.0
    tangent=slot_x-2; mouth=2*tangent-cx-63.45+math.pi*1.5
    oldzones={z.GetZoneName():z for z in b.Zones() if 'Seeed optical' in z.GetZoneName() or 'Camera flex under' in z.GetZoneName()}
    oldslot=min(bounds(z)[1] for z in oldzones.values())+2.35
    oldfab=[(k.B_Fab,(cx-7,oldslot-2.35,cx+7,cy+4.5)),
            (k.F_Fab,(cx-7,oldslot-2.35,cx+7,point(fps['J501'].GetPosition())[1]-5.7-.1))]
    for z in oldzones.values():b.Remove(z)
    drawings=list(b.GetDrawings())
    for s in drawings:
        if not isinstance(s,k.PCB_SHAPE):continue
        x,y=point(s.GetCenter())
        if s.GetLayer()==k.Edge_Cuts and abs(x-cx)<7.1 and abs(y-oldslot)<2.1:b.Remove(s);continue
        for layer,(a,c,A,C) in oldfab:
            if layer==s.GetLayer() and ((min(abs(x-a),abs(x-A))<.002 and abs(y-(c+C)/2)<.002)
                                        or (min(abs(y-c),abs(y-C))<.002 and abs(x-cx)<.002)):
                b.Remove(s);break
    # The ribbon turns about a vertical slot; the sensor is rotated 90 degrees around its optical axis.
    for x in (slot_x-2,slot_x+2):util['line'](b,k.Edge_Cuts,(x,cy-5),(x,cy+5),.05)
    util['arc'](b,k.Edge_Cuts,(slot_x-2,cy-5),(slot_x,cy-7),(slot_x+2,cy-5))
    util['arc'](b,k.Edge_Cuts,(slot_x+2,cy+5),(slot_x,cy+7),(slot_x-2,cy+5))
    slotbox=(slot_x-2.35,cy-7.35,slot_x+2.35,cy+7.35)
    neck=(cx+4.25,cy-3.25,slot_x-2.35,cy+3.25)
    lens=(cx-4.5,cy-4.5,cx+4.5,cy+4.5)
    frontpath=(mouth+.73,cy-7,slot_x+2.35,cy+7)
    for name,layer,bb in [('Seeed camera terminal and slot',k.B_Cu,slotbox),('Seeed camera rear neck',k.B_Cu,neck),
                          ('Seeed optical head',k.B_Cu,lens),('Camera flex under display, slot to J501 mouth',k.F_Cu,frontpath)]:
        util['area'](b,name,layer,bb)
    for yy in [-3,3]:util['line'](b,k.B_Fab,(cx+4.25,cy+yy),(tangent,cy+yy),.10)
    util['rectangle'](b,k.F_Fab,mouth,cy-6.25,slot_x+2-mouth,12.5)
    util['put'](fps['J501'],mouth-5.7,cy,False,90)
    # Keep the pair symmetric and the rear ribbon clear of their frames.
    for ref,x in [('LS1',83),('LS2',119)]:fps[ref].SetPosition(vec(x,57))
    parts={p.get('ref'):p for p in netlist.findall('components/comp')}
    for ref,f in fps.items():f.SetSheetfile(f.GetSheetfile().replace('-r2','-r3'))
    pinmap={}
    for n in netlist.findall('nets/net'):
        name=n.get('name').replace('/','{slash}');net=b.FindNet(name)
        if not net:
            net=k.NETINFO_ITEM(b,name);b.Add(net)
        for p in n.findall('node'):pinmap[p.get('ref'),p.get('pin')]=(net,p)
    new=[ref for ref in parts if ref.endswith(('701','702','703','704')) and ref not in fps]
    for ref in new:
        c=parts[ref];f=util['component_fp'](dest/'libraries',c.findtext('footprint'));b.Add(f);fps[ref]=f
        f.SetReference(ref);f.SetValue(c.findtext('value'));f.Reference().SetVisible(False);f.Value().SetVisible(False)
        sp=c.find('sheetpath');f.SetPath(k.KIID_PATH(sp.get('tstamps')+c.findtext('tstamps')))
        f.SetSheetfile(c.find('property[@name="Sheetfile"]').get('value'));f.SetSheetname(sp.get('names').strip('/'))
        for field in c.findall('fields/field'):
            key=field.get('name')
            if key not in ('Footprint','Value','Reference'):
                f.SetField(key,field.text or '');f.GetField(key).SetVisible(False)
        util['put'](f,0,0,True,0)
    for ref in ['U2',*new]:
        for p in fps[ref].Pads():
            key=ref,p.GetNumber()
            if key in pinmap:
                net,node=pinmap[key];p.SetNet(net);p.SetPinFunction(node.get('pinfunction',''));p.SetPinType(node.get('pintype',''))
    gps_y=top+8.15
    anchors={'U701':(101,gps_y,0),'R701':(109.1,gps_y-3.30,90),
             'C701':(88.4,gps_y-1.5,0),'C702':(92.1,gps_y-1.5,0),
             'C703':(88.4,gps_y+1.2,0),'C704':(92.1,gps_y+1.2,0),
             'R702':(109.1,gps_y+2.1,90),'R703':(111.2,gps_y+2.1,90)}
    # With power on pins 8/9, put the two small bypasses on the module side of the bulk capacitors.
    for ref,(x,y,ang) in anchors.items():util['put'](fps[ref],x,y,True,ang)
    gps=fps['U701'];rfkeep=bounds(list(gps.Zones())[0])
    battery=(71.25,92,130.75,170.5)
    rear_special=[battery,slotbox,neck,lens]
    front_special=[frontpath,rfkeep]
    # Keep servicing and sensing parts grouped by function in the exposed side strips.
    # The microphone filters and battery temperature network remain beside their analog nodes.
    rail={}
    for refs,x,ys in [(['TP401','TP402','TP403','TP404','TP405','TP406'],right-1.8,[108,111,114,135,138,141]),
                        (['TP1','TP2','TP3','TP4','TP5'],left+3.5,[108,111,114,137,140])]:
        for ref,y in zip(refs,ys):rail[ref]=(x,y,0)
    for ref,x,yy,ang in [('C9',left+2.6,160.5,90),('R16',left+4.65,160.5,90),
                         ('C10',right-2.6,160.5,90),('R17',right-4.65,160.5,90)]:
        rail[ref]=(x,yy,ang)
    # Move the thermistor comparator and divider together, with decoupling at the IC.
    for ref,dx,y,ang in [('U12',3.8,142.8,90),('C41',2.05,138.6,90),('R30',4.85,138.6,90),
                         ('R31',2.1,134.9,90),('R32',4.7,134.9,90),('R33',2.1,131.8,90),('R34',4.7,131.8,90)]:
        rail[ref]=(left+dx,y,ang)
    # Reserve a continuous gap between the two LEDs for the comparator group.
    for i,yy in enumerate((107.7,110.45,113.2,115.95,118.7),1):rail['TP'+str(i)]=(left+1.8,yy,0)
    for ref,(x,y,ang) in rail.items():util['put'](fps[ref],x,y,True,ang)
    # The switch isolation diodes can leave the screen cavity. Place all twenty in
    # two lanes beside the pack, biased toward their own key row and wiring side.
    diode_obstacles=[bounds(f) for f in fps.values() if f.IsFlipped()]+rear_special
    stations=[y/2 for y in range(186,342)]
    for index, i in enumerate([*range(1,17),18,19,20,21]):
        row,col=divmod(index,5);west=col<2 or (col==2 and row%2==0)
        edge=left if west else right;direction=1 if west else -1
        f=fps['D'+str(i)];util['put'](f,0,0,True,90);a,c,A,C=bounds(f)
        target=(110.3,135.4,155.8,167.2)[row]
        choices=sorted((opposite,abs(y-target),lane,y) for opposite in (False,True) for lane in (1.8,5.1) for y in stations)
        for opposite,_,lane,y in choices:
            x=edge+direction*lane
            if opposite:x=202-x
            bb=(x+a,y+c,x+A,y+C)
            if not any(hits(bb,o,.35) for o in diode_obstacles):
                util['put'](f,x,y,True,90);rail[f.GetReference()]=(x,y,90);diode_obstacles.append(bb);break
        else:raise ValueError('No side-rail station for '+f.GetReference())
    fixed=set(anchors)|set(rail)|{'J501','J601','LS1','LS2'}
    for ref,f in fps.items():
        if ref.startswith(('J','MK','SW','LED','ANT')) or (f.GetLayer()==k.F_Cu and point(f.GetPosition())[1]>py+panel['height']):fixed.add(ref)
    # Preserve every unaffected footprint. Only colliders with a revised exclusion or fixed group need to move.
    occupied={k.B_Cu:list(rear_special),k.F_Cu:list(front_special)}
    occupied[k.F_Cu].extend([bounds(z) for z in b.Zones() if z.GetZoneName().startswith('Johanson')])
    occupied[k.B_Cu].extend([bounds(z) for z in b.Zones() if z.GetZoneName().startswith('Johanson')])
    # Lower section of the folded panel tail.
    lcd=fps['J601'];jx,jy=point(lcd.GetPosition());occupied[k.F_Cu].append((jx-11,jy+3.3,jx+11,py+panel['height']+2.5))
    for f in fps.values():
        for p in f.Pads():
            if p.GetDrillSize().x:
                x,y=point(p.GetPosition());w,h=point(p.GetDrillSize())
                other=k.F_Cu if f.IsFlipped() else k.B_Cu
                occupied[other].append((x-w/2-.2,y-h/2-.2,x+w/2+.2,y+h/2+.2))
    for ref in fixed:occupied[fps[ref].GetLayer()].append(bounds(fps[ref]))
    pending=[]
    for ref,f in sorted(fps.items()):
        if ref in fixed:continue
        bb=bounds(f);occ=occupied[f.GetLayer()]
        if any(hits(bb,x,0) for x in occ):pending.append((ref,f))
        else:occ.append(bb)
    hidden=(px+.55,py+.55,px+panel['width']-.55,py+panel['height']-.55)
    for ref,f in sorted(pending,key=lambda row:-(bounds(row[1])[2]-bounds(row[1])[0])*(bounds(row[1])[3]-bounds(row[1])[1])):
        x,y=point(f.GetPosition());a,c,A,C=bounds(f);region=(left+.6,top+.6,right-.6,191.5) if f.IsFlipped() else hidden
        occ=occupied[f.GetLayer()]
        for _,dx,dy in offsets:
            moved=(a+dx,c+dy,A+dx,C+dy)
            if (region[0]<=moved[0] and region[1]<=moved[1] and region[2]>=moved[2] and region[3]>=moved[3]
                and not any(hits(moved,o,.30) for o in occ)):
                f.SetPosition(vec(x+dx,y+dy));occ.append(moved);break
        else:raise ValueError('No clearance for '+ref)
    # Connect the antenna link locally, outside the footprint antenna keepout.
    resistor=fps['R701']
    if resistor.FindPadByNumber('1').GetPosition().y>resistor.FindPadByNumber('2').GetPosition().y:
        resistor.SetOrientationDegrees(resistor.GetOrientationDegrees()+180)
    for pin,lead in [('16','1'),('17','2')]:
        a=gps.FindPadByNumber(pin);e=resistor.FindPadByNumber(lead);ax,ay=point(a.GetPosition());ex,ey=point(e.GetPosition())
        corner=vec(ex-abs(ey-ay),ay);copper(b,a.GetPosition(),corner,a.GetNet());copper(b,corner,e.GetPosition(),a.GetNet())
    output=dest/size/f'LAB-Pocket-S31-{size}-r3.kicad_pcb'
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/output.name;k.SaveBoard(str(target),b);output.write_text(target.read_text().replace('${KICAD10_3DMODEL_DIR}/RF_GPS.3dshapes/Quectel_L96.step',
                    '${KIPRJMOD}/../libraries/models-r3/L96-M33-envelope-r3.wrl'))
    print(size,'slot',round(oldslot,3),'to',round(cy,3),'X',slot_x,'mouth',round(mouth,3),'lens',cx,cy,'rear rails',len(rail),'other relocated',[r for r,f in pending])
offsets=sorted((x*x+y*y,x/2,y/2) for x in range(-80,81) for y in range(-80,81))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('r2','dest','size','xml'):p.add_argument(arg,type=str if arg=='size' else Path)
    args=p.parse_args();build(args.r2,args.dest,args.size,args.xml)
