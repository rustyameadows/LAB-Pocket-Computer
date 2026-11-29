"""Build using KiCad's system Python. Arguments: REV4_SOURCE OUTPUT."""
from pathlib import Path
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
import sys, runpy, re, shutil, json
root,out=map(lambda a:Path(a).resolve(),sys.argv[1:]); dest=out/'electrical'
draw=runpy.run_path(str(root/'s31-r1/source/build-schematics-r1.py'))
uid=draw['uid']; name='LAB-40-pack-terminal-r7'
lib=dest/'R7-Terminal.pretty';lib.mkdir(exist_ok=True)
board=k.BOARD();board.GetDesignSettings().SetBoardThickness(k.FromMM(.60))
def xy(x,y): return k.VECTOR2I(k.FromMM(40+x),k.FromMM(50-y))
def size(x,y): return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def net(b,n):
    if not b.FindNet(n): b.Add(k.NETINFO_ITEM(b,n))
    return b.FindNet(n)
parts=[]
def land(ref,n,x,y,w,h,back):
    model=('Wipe' if back else 'Wire')+'-'+str(w)+'x'+str(h)
    f=k.FOOTPRINT(board); f.SetFPID(k.LIB_ID('R7-Terminal',model)); f.SetPosition(xy(x,y))
    f.SetReference(ref);f.SetValue(model);f.SetLayer(k.B_Cu if back else k.F_Cu)
    field=k.PCB_FIELD(f,k.FIELD_T_USER,"MPN");field.SetText(model);field.SetVisible(False);f.Add(field)
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    p=k.PAD(f);p.SetAttribute(k.PAD_ATTRIB_SMD);p.SetShape(k.PAD_SHAPE_ROUNDRECT);p.SetRoundRectRadiusRatio(.08)
    p.SetNumber('1');p.SetSize(size(w,h));p.SetPosition(xy(x,y));ls=k.LSET()
    for layer in ((k.B_Cu,k.B_Mask) if back else (k.F_Cu,k.F_Mask)):ls.AddLayer(layer)
    p.SetLayerSet(ls);f.Add(p);board.Add(f);p.SetNet(net(board,n));f.SetPath(k.KIID_PATH('/'+uid(name+'/component/'+ref)))
    # A library footprint is defined on F.Cu at the origin, even when placed on B.Cu.
    lf=k.FOOTPRINT(f)
    if back: lf.Flip(lf.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
    lf.SetPosition(size(0,0));lf.SetOrientationDegrees(0);lf.SetReference('REF**')
    k.PCB_IO_KICAD_SEXPR().FootprintSave(str(lib),lf)
    parts.append(dict(ref=ref,mpn=model,value=model,footprint='R7-Terminal:'+model,pins=[['1',n,'passive',n]]))
def track(n,l,pts,w):
    for a,b in zip(pts,pts[1:]):
        if a==b: continue
        t=k.PCB_TRACK(board);t.SetStart(xy(*a));t.SetEnd(xy(*b));t.SetWidth(k.FromMM(w));t.SetLayer(l);t.SetNet(net(board,n));board.Add(t)
def via(n,x,y):
    v=k.PCB_VIA(board);v.SetPosition(xy(x,y));v.SetWidth(k.FromMM(.62));v.SetDrill(k.FromMM(.30));v.SetViaType(k.VIATYPE_THROUGH);v.SetNet(net(board,n));board.Add(v)
def outline(board,pts):
    for p,q in zip(pts,pts[1:]+pts[:1]):
        e=k.PCB_SHAPE(board);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(xy(*p));e.SetEnd(xy(*q));e.SetLayer(k.Edge_Cuts);e.SetWidth(k.FromMM(.05));board.Add(e)
outline(board,[(-29.6,-37.48),(29.6,-37.48),(29.6,-47),(24.5,-47),(24.5,-42.68),(-24.5,-42.68),(-24.5,-47),(-29.6,-47)])
# Physical positions of four original mating pads. New signals flank those pads.
pads=[(5,'PACK_SDA',-8,-41.59,-45.65),(1,'PACK_POS',-4.8,-40.14,-40.14),(2,'PACK_TS',-1.6,-38.63,-38.63),
      (3,'GND',1.6,-38.63,-38.63),(4,'PACK_RATE',4.8,-40.14,-40.14),(6,'PACK_SCL',8,-41.59,-45.65)]
for i,n,x,lane,wy in pads:
    side=1 if x>0 else -1
    land('K'+str(i),n,x,-39.7,2.25,3.25,True)
    power=n in ('PACK_POS','GND')
    land('W'+str(i),n,side*27.1,wy,2.15,1.23 if power else 1.05,False)
    esc=-41.80; wire=.62 if power else .22
    track(n,k.B_Cu,[(x,-39.7),(x,esc)],wire)
    via(n,x,esc)
    if power:
        # Two parallel vias share the battery current.
        xx=x+side*.64;via(n,xx,esc)
        for la in (k.F_Cu,k.B_Cu): track(n,la,[(x,esc),(xx,esc)],.4)
    middle=side*25.45
    track(n,k.F_Cu,[(x,esc),(x,lane),(middle,lane),(middle,wy),(side*27.1,wy)],wire)
# Extra battery and return lands supply the future lid alongside the two bus lands.
for ref,n,side,start in [('W7','PACK_POS',-1,-40.14),('W8','GND',1,-38.63)]:
    ex=side*28.65
    land(ref,n,side*27.1,-43.2,2.15,1.4,False)
    track(n,k.F_Cu,[(side*27.1,start),(ex,start),(ex,-43.2),(side*27.1,-43.2)],.43)
k.SaveBoard(str(dest/(name+'.kicad_pcb')),board)
defs={}; lid='R7_Pack';rid=uid(name)
sid=draw['draw_parts'](dict(parts=parts,title='R7 battery cartridge / six-contact terminal board',
    notes=['K1 to K4 retain the previous spring locations. K5 SDA and K6 SCL are new.',
           'W1/W3 connect to protected cell output. A 10k thermistor connects W2 to W8 (ground).',
           'W4 is the hardware rate strap. Keep open for the thin pack. W5/W6/W7/W8 are the lid port.']),
    name,name,rid,defs,lid,dest)
sheet=dest/(name+'.kicad_sch');s=sheet.read_text();sheetid=re.search(r'\(uuid ([\w-]+)\)',s)[1]
sheet.write_text(s.replace('/'+rid+'/'+sid,'/'+sheetid).replace('4 · S31 study R1','Cartridge R7'))
(dest/(lid+'-r7.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(defs.values())+')\n')
(dest/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "R7_Pack")(type "KiCad")(uri "${KIPRJMOD}/R7_Pack-r7.kicad_sym")(options "")(descr "")))\n')
(dest/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "R7-Terminal")(type "KiCad")(uri "${KIPRJMOD}/R7-Terminal.pretty")(options "")(descr "")))\n')
# Reuse the actual mounted spring footprint and orientation from the previous host.
prev=k.LoadBoard(str(next((root/'battery-cartridge-r4/electrical/40').glob('*.kicad_pcb'))))
host=k.BOARD(); coords=[]
for i,n,x,*_ in pads:
    sample=prev.FindFootprintByReference('J90'+str(i if i<5 else 1))
    f=k.FOOTPRINT(sample);f.SetUuid(k.KIID())
    for item in [*f.Pads(),*f.GraphicalItems(),*f.GetFields()]: item.SetUuid(k.KIID())
    f.SetReference('J90'+str(i) if i<5 else 'J'+str(910+i))
    f.SetPosition(size(101-x,162.7));host.Add(f)
    for p in f.Pads(): p.SetNet(net(host,n))
    coords.append(dict(pack='K'+str(i),host=f.GetReference(),net=n,pack_x=x,pack_y=-39.7,host_x=round(101-x,2),host_y=162.7,land_z=1.50))
# The overlay contains placement datums only. It is intentionally not a fabrication PCB.
k.SaveBoard(str(dest/'LAB-40-host-contact-placement-only-r7.kicad_pcb'),host)
(out/'validation/contact-datums-r7.json').write_text(json.dumps(coords,indent=2)+'\n')
