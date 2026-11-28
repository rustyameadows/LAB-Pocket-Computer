"""Build the V2 pack boards and both full host projects with KiCad's Python."""
import json, os, re, runpy, shutil, sys
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parents[1]
donor=Path(os.environ.get('LAB_REV4',root.parent))
if not (donor/'s31-r8').exists(): donor=Path.home()/'dev/LAB-Pocket-Computer/hardware/rev-4'
sch=runpy.run_path(str(donor/'s31-r1/source/build-schematics-r1.py'))
dst=root/'electrical'
libdir=Path('/usr/share/kicad/footprints')
fix='Mounting_Wuerth:Mounting_Wuerth_WA-SMSI-M1.6_H2.5mm_ThreadDepth1.5mm_NoNPTH_97730256330'
ph='Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal'
res='Resistor_SMD:R_0603_1608Metric'
spring='LAB-Battery:Harwin-S7121-42R-v2'
nets=('PACK_POS','PACK_TS','GND','PACK_RATE')
xs=(-4.8,-1.6,1.6,4.8)
def vec(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def net(b,n):
    v=b.FindNet(n)
    if not v: v=k.NETINFO_ITEM(b,n); b.Add(v)
    return v
def mm(v):return (v.x/1e6,v.y/1e6)
def layers(*vals):
    s=k.LSET()
    for v in vals:s.AddLayer(v)
    return s
def pad(f,num,x,y,w,h,back=False,paste=False):
    p=k.PAD(f);p.SetNumber(str(num));p.SetShape(k.PAD_SHAPE_ROUNDRECT);p.SetRoundRectRadiusRatio(.08)
    p.SetSize(vec(w,h));p.SetAttribute(k.PAD_ATTRIB_SMD);p.SetPosition(vec(x,y))
    l=[k.B_Cu,k.B_Mask] if back else [k.F_Cu,k.F_Mask]
    if paste:l.append(k.B_Paste if back else k.F_Paste)
    p.SetLayerSet(layers(*l));f.Add(p);return p
def track(b,n,l,pts,width):
    for a,z in zip(pts,pts[1:]):
        if a==z:continue
        t=k.PCB_TRACK(b);t.SetStart(vec(*a));t.SetEnd(vec(*z));t.SetWidth(k.FromMM(width));t.SetNet(net(b,n));t.SetLayer(l);b.Add(t)
def via(b,n,x,y,dia=.50,drill=.25):
    v=k.PCB_VIA(b);v.SetPosition(vec(x,y));v.SetViaType(k.VIATYPE_THROUGH);v.SetWidth(k.FromMM(dia));v.SetDrill(k.FromMM(drill));v.SetNet(net(b,n));b.Add(v)
def stock(b,ref,fp,xy,back=False,rotation=0):
    lib,name=fp.split(':');f=k.FootprintLoad(str(libdir/(lib+'.pretty')),name)
    f.SetFPID(k.LIB_ID(lib,name));f.SetReference(ref);f.SetValue(name);f.SetPosition(vec(*xy))
    b.Add(f)
    if back:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
    if rotation:f.SetOrientationDegrees(rotation)
    f.Reference().SetVisible(False);f.Value().SetVisible(False);return f
def single(b,ref,fp,xy,wh,n,back=True,paste=False):
    f=k.FOOTPRINT(b);f.SetFPID(k.LIB_ID(*fp.split(':')));f.SetReference(ref);f.SetValue(fp.split(':')[-1])
    f.SetPosition(vec(*xy));f.SetLayer(k.B_Cu if back else k.F_Cu);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    p=pad(f,1,*xy,*wh,back,paste);b.Add(f)
    if n:p.SetNet(net(b,n))
    return f
def pack(kind):
    b=k.BOARD();b.GetDesignSettings().SetBoardThickness(k.FromMM(.8))
    # Local CAD Y points toward camera. KiCad page Y grows toward the USB.
    def xy(x,y):return (30+x,50-y)
    def line(n,l,pts,w=.42):track(b,n,l,[xy(*p) for p in pts],w)
    def jump(n,p,d=.65):via(b,n,*xy(*p),max(d,.65),.30)
    end=-36.5 if kind=='jauch' else -28.7
    outline=[(-11.5,-42),(11.5,-42),(11.5,end),(-11.5,end)]
    for a,c in zip(outline,outline[1:]+outline[:1]):
        e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(vec(*xy(*a)));e.SetEnd(vec(*xy(*c)));e.SetLayer(k.Edge_Cuts);e.SetWidth(k.FromMM(.05));b.Add(e)
    rate='GND' if kind!='slim' else 'RATE_ISOLATED'
    for i,(x,n) in enumerate(zip(xs,(*nets[:3],rate)),1):
        single(b,'K'+str(i),'LAB-Battery:Hard-gold-2.25x3.25',xy(x,-39.7),(2.25,3.25),n)
    if kind=='jauch':
        for i,(x,n) in enumerate([(-8,'PACK_POS'),(-2,'PACK_TS'),(2,'GND'),(8,'GND')],1):
            single(b,'W'+str(i),'LAB-Battery:Wire-land',xy(x,-39.65),(2.2,2.6),n,False)
        for x,n,vx,vy,wx in [(-4.8,'PACK_POS',-7.,-39.7,-8),(-1.6,'PACK_TS',-1.6,-37.6,-2),(1.6,'GND',1.6,-37.6,2),(4.8,'GND',7.,-39.7,8)]:
            line(n,k.B_Cu,[(x,-39.7),(vx,vy)],.75 if n!='PACK_TS' else .28);jump(n,(vx,vy),.60)
            line(n,k.F_Cu,[(vx,vy),(wx,-39.65)],.75 if n!='PACK_TS' else .28)
        line('GND',k.F_Cu,[(2,-39.65),(3,-40.65),(7,-40.65),(8,-39.65)],.65)
    else:
        # Header opens towards the empty lead bay. Build using actual library pad coordinates.
        j=stock(b,'J1',ph,xy(0,-34.0),rotation=180)
        for p in j.Pads():
            if p.GetNumber() in ('1','2'):p.SetNet(net(b,'PACK_POS' if p.GetNumber()=='1' else 'GND'))
        for ref,x,n in [('W2',-8,'PACK_TS'),('W3',8,'GND')]:
            single(b,ref,'LAB-Battery:Sensor-land',xy(x,-33.0),(2,2.6),n,False)
        # Use independent upper-side routes after escaping each wipe area.
        for x,n,dx,dy in [(-4.8,'PACK_POS',-5.0,-37.45),(-1.6,'PACK_TS',-3.0,-40.95),(1.6,'GND',3.0,-40.95)]:
            line(n,k.B_Cu,[(x,-39.7),(dx,dy)],.65 if n!='PACK_TS' else .25);jump(n,(dx,dy))
        line('PACK_TS',k.F_Cu,[(-3.0,-40.95),(-7.2,-40.95),(-8,-40.7),(-8,-33)],.28)
        line('PACK_POS',k.F_Cu,[(-5,-37.45),(-3,-39.45),(.3,-39.45),(1,-38.75),(1,-36.85)],.65)
        line('GND',k.B_Cu,[(1.6,-39.7),(1.6,-37.70),(-1,-35.1)],.6)
        jump('GND',(-1,-35.1));line('GND',k.F_Cu,[(-1,-35.1),(-1,-36.85)],.6)
        line('GND',k.F_Cu,[(3.0,-40.95),(6,-40.95),(8,-39.5),(8,-33)],.65)
        if kind!='slim':line('GND',k.B_Cu,[(4.8,-39.7),(1.6,-39.7)],.75)
    k.SaveBoard(str(dst/f'{kind}-internal-terminal-v2.kicad_pcb'),b)
def props(ref,mpn,fp,pins,sheet):
    return dict(ref=ref,mpn=mpn,footprint=fp,local_datasheet='${KIPRJMOD}/../../references/'+sheet,pins=pins)
def model_spring(f):
    m=k.FP_3DMODEL();m.m_Filename='${KIPRJMOD}/../LAB-Battery.3dshapes/Harwin-S7121-42R-v2.wrl'
    f.Add3DModel(m);f.SetAttributes(k.FP_SMD)
def host(sz):
    base=donor/'s31-r8'/sz; out=dst/sz;out.mkdir(exist_ok=True)
    old=f'LAB-Pocket-S31-{sz}-r8'; name=f'LAB-Pocket-S31-{sz}-battery-v2'
    for f in base.iterdir():
        if f.suffix not in ('.kicad_sch','.kicad_sym','.kicad_pro') and f.name not in ('fp-lib-table','sym-lib-table'):continue
        raw=f.read_text().replace(old,name).replace(f'S31_{sz}-r8',f'S31_{sz}-battery-v2')
        raw=raw.replace('S31 layout R8','S31 battery V2').replace('USB receptacle, charger and bonded pack harness','USB receptacle, charger and battery pack interface')
        if f.name==old+'-power.kicad_sch':
            raw=re.sub(r'^\(symbol \(lib_id [^\n]*"Reference" "J6".*?\n(?:\((?:wire|global_label) [^\n]+\n){6}','',raw,flags=re.M)
            raw=raw.replace('J6 harness: pin 1 pack negative and sensor return, pin 2 pouch NTC, pin 3 protected pack positive.','J901–J904 mate to the removable battery terminal board. See Battery contact interface.')
            raw=raw.replace('R26 sets 890 mA nominal fast charge.', 'R26 sets 403 mA nominal. Large packs strap the RATE branch for 892 mA.')
            raw=re.sub(r'^\(symbol .*?"Reference" "R26"[^\n]+',lambda m:m[0].replace('"1k"','"2.21k"').replace('CRCW06031K00FKEA','CRCW06032K21FKEA'),raw,flags=re.M)
        if f.name==old+'-support-battery.kicad_sch':
            raw=raw.replace('103AT-2','103JT-025').replace('is bonded to the pouch and wired into J6','is bonded to the pouch inside the cartridge and returns through the spring interface')
            raw=raw.replace('datasheets/103JT-025.pdf','../references/Semitec-JT-v2.pdf')
        (out/f.name.replace(old,name).replace(f'S31_{sz}-r8',f'S31_{sz}-battery-v2')).write_text(raw)
    master=out/(name+'.kicad_sch');raw=master.read_text();rid=re.search(r'\(uuid ([\w-]+)\)',raw)[1]
    ptype=lambda n,value,num='1':[num,value,'passive',n]
    parts=[props('J'+str(901+i),'S7121-42R',spring,[ptype(n,'Contact')],'Harwin-S7121R-r1.pdf') for i,n in enumerate(nets)]
    parts.append(props('R901','CRCW06031K82FKEA',res,[ptype('CHG_ISET','1'),ptype('PACK_RATE','2','2')],'CRCW0603.pdf'));parts[-1]['value']='1.82k'
    for ref in ['H901','H902']:parts.append(props(ref,'97730256330R',fix,[ptype(None,'Mechanical')],'Wurth-97730256330R-v2.pdf'))
    lib={}; title='Battery contact interface';sn=name+'-pack-interface'
    sid=sch['draw_parts'](dict(parts=parts,title=title,notes=['Four independent rear SMT contacts. Slim pack leaves RATE open. Large packs connect RATE to GND.',
            'H901 and H902 are isolated blind-thread board mounts. All battery leads stay in the cartridge.']),sn,name,rid,lib,'S31_'+sz,out)
    leaf=out/(sn+'.kicad_sch');leaf.write_text(leaf.read_text().replace('4 · S31 study R1','Battery system V2'))
    slib=out/f'S31_{sz}-battery-v2.kicad_sym';slib.write_text(slib.read_text().rstrip()[:-1]+'\n'+'\n'.join(lib.values())+')\n')
    prop=sch['prop'];sheet=f'(sheet (at 200 341) (size 167 17) (stroke (width .25)(type default)) (fill (type none)) (uuid {sid}) '+prop('Sheetname',title,200,339)+prop('Sheetfile',sn+'.kicad_sch',200,360)+f'(instances (project "{name}" (path "/{rid}" (page "30")))))'
    master.write_text(raw.replace('(embedded_fonts no))',sheet+'\n(embedded_fonts no))'))
    b=k.LoadBoard(str(base/(old+'.kicad_pcb')));b.Remove(b.FindFootprintByReference('J6'))
    r=b.FindFootprintByReference('R26');r.SetValue('2.21k')
    if r.HasField('MPN'):r.GetField('MPN').SetText('CRCW06032K21FKEA')
    added=[]
    for i,(x,n) in enumerate(zip(xs,nets)):
        f=single(b,'J'+str(901+i),spring,(101-x,174.2),(1.9,3.1),n,True,True);f.SetValue('S7121-42R');model_spring(f);added.append(f)
    for i,pos in enumerate([(95,88.7),(101,180.5)]):
        f=stock(b,'H'+str(901+i),fix,pos,True);f.SetValue('97730256330R');added.append(f)
    f=stock(b,'R901',res,(96.8,182.1),True);f.SetValue('1.82k');added.append(f)
    for pin,n in [('1','CHG_ISET'),('2','PACK_RATE')]:f.FindPadByNumber(pin).SetNet(net(b,n))
    for f in added:
        ref=f.GetReference();f.SetPath(k.KIID_PATH('/'+sid+'/'+sch['uid'](name+'/component/'+ref)))
    # Short bottom escapes preserve the QFN soldermask web. Use separate inner signal layers.
    def esc(n,a,v,w=.25):
        track(b,n,k.B_Cu,[a,v],w)
        via(b,n,*v,.5,.25);return v
    def bus(n,layer,items,w):
        for a,z in zip(items,items[1:]):track(b,n,layer,[a,z],w)
    def center(ref,pn):return mm(b.FindFootprintByReference(ref).FindPadByNumber(pn).GetPosition())
    for ref,pn,x,y,dx,dy in [('U11','1',90.0625,174.85,88.75,175.25),('U11','2',90.0625,174.35,88.75,174.10),('U11','16',90.75,175.5375,90.45,176.34)]:
        n=b.FindFootprintByReference(ref).FindPadByNumber(pn).GetNetname();esc(n,(x,y),(dx,dy),.20)
    track(b,'PACK_POS',k.B_Cu,[(90.0625,173.85),(89.79,173.85),(89.29,174.35),(90.0625,174.35)],.20)
    coords={}
    for i,n in enumerate(nets):
        x=101-xs[i]
        coords[n]=esc(n,(x,174.2),(x,176.15),.78 if n in ('PACK_POS','GND') else .26)
    def endpoint(n,ref,pn,v):return esc(n,center(ref,pn),v)
    poscap=endpoint('PACK_POS','C20','1',(93.6,183.0))
    bus('PACK_POS',k.In2_Cu,[poscap,coords['PACK_POS'],(105.8,173.2),(103.8,171.2),(91.65,171.2),(88.75,174.10)],.8)
    bus('PACK_TS',k.In3_Cu,[coords['PACK_TS'],(101,174.55),(95.6,174.55),(94.65,175.5),(89,175.5),(88.75,175.25)],.23)
    ground=endpoint('GND','R26','2',(90.75,179.25))
    t=endpoint('GND','C20','2',(93.7,181.05))
    # Connect external ground to charger exposed paddle and existing ground net.
    via(b,'GND',91.5,174.1,.46,.22)
    bus('GND',k.In4_Cu,[coords['GND'],(91.5,174.1),ground,t],.65)
    iref=endpoint('CHG_ISET','R26','1',(88.65,180.48))
    cp=center('R901','1');ip=esc('CHG_ISET',cp,(cp[0],182.90))
    bus('CHG_ISET',k.In5_Cu,[(90.45,176.34),iref,ip],.23)
    cp=center('R901','2');rate=esc('PACK_RATE',cp,(cp[0],183.0))
    bus('PACK_RATE',k.In6_Cu,[coords['PACK_RATE'],rate],.23)
    k.SaveBoard(str(out/(name+'.kicad_pcb')),b)
    tbl=out/'fp-lib-table';tbl.write_text(tbl.read_text().rstrip()[:-1]+' (lib (name "LAB-Battery")(type "KiCad")(uri "${KIPRJMOD}/../LAB-Battery.pretty")(options "")(descr "")))\n')
if __name__=='__main__':
    dst.mkdir(exist_ok=True)
    local=dst/'LAB-Battery.pretty';local.mkdir(exist_ok=True)
    f=k.FOOTPRINT(None);f.SetFPID(k.LIB_ID('LAB-Battery',spring.split(':')[1]));f.SetReference('J');f.SetValue('S7121-42R');pad(f,'1',0,0,1.90,3.10,False,True)
    model_spring(f);runpy.run_path(str(root/'source/spring-model-v2.py'))['add_model'](dst)
    k.PCB_IO_KICAD_SEXPR().FootprintSave(str(local),f)
    for sz in ('40','34'):host(sz)
    for kind in ('jauch','adafruit','slim'):pack(kind)
