"""Generate the two R8 expansion schematics and placement boards from the R5 hosts.
Run with KiCad's system Python. R6 supplies the independent carrier.
"""
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import pcbnew as k

HERE = Path(__file__).resolve().parents[1]
R5 = HERE.parent / 's31-r5'
sch = runpy.run_path(str(HERE.parent/'s31-r1/source/build-schematics-r1.py'))
pcb = runpy.run_path(str(HERE.parent/'s31-r2/source/build-placement-r2.py'))
k.SwigPyIterator.next = k.SwigPyIterator.__next__

SOCKET = 'Connector_JST:JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal'
# Connector pin order follows the mating cable at both top-edge positions.
PORTS = {'A': (125, (8,9,10,11,40,41,42,43)), 'B': (77, (12,13,14,15,46,47,44,45))}
SIGNALS = {f'EXP_GP{n}' for _,gpios in PORTS.values() for n in gpios}
TITLE = 'Dual breadboard expansion ports'

def parts(letter, index):
    gpios=PORTS[letter][1]
    power=f'EXP_{letter}_3V3'
    pinout=['GND',*(f'EXP_GP{n}' for n in gpios),power]
    pin_names=['GND','D0','D1','D2','D3','A0','A1','A2','A3','3V3 OUT']
    connector = dict(ref=f'J{801+index}', mpn='SM10B-SRSS-TB(LF)(SN)',jlc='C160409',footprint=SOCKET,
                     datasheet='JST-SH-10-r7.pdf',
                     pins=[[str(i),role,'passive',net] for i,(role,net) in enumerate(zip(pin_names,pinout),1)]
                          + [['MP','Mounting tabs','passive',None]])
    switch = dict(ref=f'U{801+index}',mpn='TPS2553DBVR',jlc='C55266',footprint='Package_TO_SOT_SMD:SOT-23-6',
                  datasheet='TI-TPS2553-r7.pdf',
                  pins=[['1','IN','power_in','3V3'],['2','GND','power_in','GND'],
                        ['3','EN','input','3V3'],['4','~{FAULT}','open_collector',None],
                        ['5','ILIM','input','3V3'],['6','OUT','power_out',power]])
    caps=[]
    for n,(value,mpn,rail) in enumerate([('100n','C0603C104K5RACTU','3V3'),('1u','C0603C105K8PACTU',power)]):
        caps.append(dict(ref=f'C{801+index*2+n}',mpn=mpn,value=value,footprint='Capacitor_SMD:C_0603_1608Metric',
                         datasheet=mpn+'.pdf',pins=[['1','1','passive',rail],['2','2','passive','GND']]))
    return [connector,switch,*caps]

def schematic(size):
    dest=HERE/size
    dest.mkdir(exist_ok=True)
    name=f'LAB-Pocket-S31-{size}-r8'
    for src in (R5/size).iterdir():
        if src.suffix not in ('.kicad_pro','.kicad_sym','.kicad_sch') and src.name not in ('fp-lib-table','sym-lib-table'):
            continue
        raw=src.read_text().replace(size+'-r5',size+'-r8').replace('S31 layout R5','S31 layout R8')
        (dest/src.name.replace('-r5','-r8')).write_text(raw)
    master=dest/(name+'.kicad_sch')
    raw=master.read_text()
    root=re.search(r'\(uuid ([\w-]+)\)',raw)[1]
    notes=['On both ports pin 1 is ground, pins 2–5 are D0–D3, pins 6–9 are A0–A3, and pin 10 is the protected 3.3 V output.',
           'ILIM and EN tie to IN. Current-limit threshold is 50 to 100 mA over tolerance, 75 mA typical.',
           'Use 3.3 V logic. The supply pin is an output. The cable connector is JST SHR-10V-S or SHR-10V-S-B.']
    symbols={}
    sheetname=name+'-expansion'
    sid=sch['draw_parts'](dict(title=TITLE,parts=parts('A',0)+parts('B',1),notes=notes),sheetname,name,root,symbols,'S31_'+size,dest)
    leaf=dest/(sheetname+'.kicad_sch')
    leaf.write_text(leaf.read_text().replace('S31 study R1','S31 layout R8'))
    lib=dest/f'S31_{size}-r8.kicad_sym'
    lib.write_text(lib.read_text().rstrip()[:-1]+'\n'+'\n'.join(symbols.values())+')\n')
    prop=sch['prop']
    sheet=(f'(sheet (at 20 341) (size 167 17) (stroke (width .25)(type default)) (fill (type none)) (uuid {sid}) '
           +prop('Sheetname',TITLE,20,339,justify='left')+prop('Sheetfile',sheetname+'.kicad_sch',20,360,justify='left')
           +f'(instances (project "{name}" (path "/{root}" (page "29")))))\n'
           +sch['text']('Sixteen independent I/O lines and two protected 3.3 V outputs',24,349.7,1.7,name+'port-index'))
    master.write_text(raw.replace('(embedded_fonts no))',sheet+'\n(embedded_fonts no))'))
    user=dest/(name+'-user-compute.kicad_sch')
    raw=user.read_text()
    for gp in [*range(8,16),*range(40,48)]:
        net=f'EXP_GP{gp}'
        if gp>=40:
            x,end,angle,side='68.58','64.77',180,'right'
            y=f'{158.75+(gp-40)*2.54:.2f}'
        else:
            x,end,angle,side='119.38','123.19',0,'left'
            y=f'{97.79+(gp-8)*2.54:.2f}'
        pattern=rf'\(no_connect \(at {re.escape(x)} {re.escape(y)}\) \(uuid [\w-]+\)\)'
        wire=f'(wire (pts (xy {x} {y}) (xy {end} {y})) (stroke (width 0) (type default)) (uuid {sch["uid"](name+net+"wire")}))'
        label=f'(global_label "{net}" (shape bidirectional) (at {end} {y} {angle}) {sch["effects"](.9,justify=side)} (uuid {sch["uid"](name+net+"label")}))'
        raw,n=re.subn(pattern,wire+'\n'+label,raw)
        assert n==1,(size,net)
    user.write_text(raw)
    return master

def build_board(size,master,netlist):
    top=192-json.loads((R5/'source/panel-envelopes-r5.json').read_text())[size]['board_height']
    board=k.LoadBoard(str(next((R5/size).glob('*.kicad_pcb'))))
    fps={f.GetReference():f for f in board.GetFootprints()}
    for f in fps.values():
        f.SetSheetfile(f.GetSheetfile().replace(size+'-r5',size+'-r8'))
    coords={}
    for i,(x,_) in enumerate(PORTS.values()):
        coords.update({f'J{801+i}':(x,top+3.30,0),f'U{801+i}':(x,top+9.50,0),
                       f'C{801+i*2}':(x-4.10,top+9.95,180),f'C{802+i*2}':(x+4.10,top+9.95,0)})
    root=ET.parse(netlist)
    for ref,(x,y,angle) in coords.items():
        c=root.find('components/comp[@ref="'+ref+'"]')
        f=pcb['component_fp'](HERE/'libraries',c.findtext('footprint'))
        board.Add(f)
        f.SetValue(c.findtext('value'));f.SetReference(ref)
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        sp=c.find('sheetpath')
        f.SetPath(k.KIID_PATH(sp.get('tstamps')+c.findtext('tstamps')))
        f.SetSheetfile(c.find('property[@name="Sheetfile"]').get('value'))
        f.SetSheetname(sp.get('names').strip('/'))
        for field in c.findall('fields/field'):
            key=field.get('name')
            if key not in ('Footprint','Value','Reference'):
                f.SetField(key,field.text or '');f.GetField(key).SetVisible(False)
        pcb['put'](f,x,y,True,angle);fps[ref]=f
    for n in root.findall('nets/net'):
        for node in n.findall('node'):
            ref=node.get('ref'); netname=n.get('name').replace('/','{slash}')
            if ref not in coords and not (ref=='U2' and netname in SIGNALS):continue
            net=board.FindNet(netname)
            if not net:
                net=k.NETINFO_ITEM(board,netname);board.Add(net)
            for pad in fps[ref].Pads():
                if pad.GetNumber()==node.get('pin'):
                    pad.SetNet(net);pad.SetPinFunction(node.get('pinfunction',''));pad.SetPinType(node.get('pintype',''))
    # Mounts are near the mating opening; solder tails must point inboard.
    for i,(letter,(x,_)) in enumerate(PORTS.items()):
        header=fps[f'J{801+i}']
        assert header.FindPadByNumber('MP').GetPosition().y<header.FindPadByNumber('1').GetPosition().y
        for title,xx,yy,height in [(letter,x+(-9 if letter=='A' else 9),top+2.65,1.4),
                                  ('G',x-5.7,top+7.45,.8),('3V3',x+5.3,top+7.45,.8)]:
            legend=k.PCB_TEXT(board);legend.SetText(title);legend.SetTextSize(pcb['vec'](height,height))
            legend.SetTextThickness(k.FromMM(.15));legend.SetLayer(k.B_SilkS);legend.SetMirrored(True)
            legend.SetPosition(pcb['vec'](xx,yy));board.Add(legend)
    runpy.run_path(str(HERE/'source/route-port-r8.py'))['route'](board,fps,PORTS)
    path=master.with_suffix('.kicad_pcb')
    with tempfile.TemporaryDirectory() as tmp:
        tmpfile=Path(tmp)/path.name;k.SaveBoard(str(tmpfile),board);shutil.copyfile(tmpfile,path)

if __name__=='__main__':
    for shared in ('libraries','datasheets'):
        shutil.copytree(HERE.parent/'s31-r7'/shared,HERE/shared,dirs_exist_ok=True)
    for size in ('34','40'):
        master=schematic(size)
        with tempfile.TemporaryDirectory() as tmp:
            xml=Path(tmp)/'board.xml'
            subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(master)],check=True)
            build_board(size,master,xml)
