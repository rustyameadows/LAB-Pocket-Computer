"""Generate matching flat schematics/footprints and link them to the three terminal PCBs."""
import runpy,re,json
from pathlib import Path
import pcbnew as k
e=runpy.run_path(str(Path(__file__).with_name('electronics-v2.py')))
dst=e['dst'];sch=e['sch'];root=e['root'];lib=dst/'LAB-Battery.pretty'
for title,w,h,bk in [('Hard-gold-2.25x3.25',2.25,3.25,True),('Wire-land',2.2,2.6,False),('Sensor-land',2,2.6,False)]:
    f=k.FOOTPRINT(None);f.SetFPID(k.LIB_ID('LAB-Battery',title));f.SetReference('K' if bk else 'W');f.SetValue(title)
    e['pad'](f,'1',0,0,w,h,False,False)
    k.PCB_IO_KICAD_SEXPR().FootprintSave(str(lib),f)
(dst/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "LAB-Battery")(type "KiCad")(uri "${KIPRJMOD}/LAB-Battery.pretty")(options "")(descr "")))\n')
def part(ref,fp,val,pins,ds=None):
    return dict(ref=ref,footprint=fp,mpn=val,pins=[[str(p),label,'passive',net] for p,label,net in pins],
                local_datasheet='${KIPRJMOD}/../references/'+ds if ds else '')
for kind in ('jauch','adafruit','slim'):
    name=kind+'-internal-terminal-v2';rid=sch['uid'](name);parts=[]
    cell={'jauch':('Jauch 246524','Jauch-246524-2025-r1.pdf'),'adafruit':('Adafruit 328','Adafruit-328-PKCell-r1.pdf'),'slim':('Adafruit 258','Adafruit-258-PKCell-r1.pdf')}[kind]
    ns=('PACK_POS','PACK_TS','GND','RATE_ISOLATED' if kind=='slim' else 'GND')
    for i,n in enumerate(ns,1):parts.append(part('K'+str(i),'LAB-Battery:Hard-gold-2.25x3.25','Hard gold contact',[(1,'Gold pad',n)]))
    if kind=='jauch':
        for i,n in enumerate(('PACK_POS','PACK_TS','GND','GND'),1):parts.append(part('W'+str(i),'LAB-Battery:Wire-land','Internal solder land',[(1,'Wire',n)]))
    else:
        for i,n in [(2,'PACK_TS'),(3,'GND')]:parts.append(part('W'+str(i),'LAB-Battery:Sensor-land','Internal sensor land',[(1,'Wire',n)]))
        parts.append(part('J1',e['ph'],'S2B-PH-SM4-TB(LF)(SN)',[(1,'Red +','PACK_POS'),(2,'Black -','GND'),('MP','Hold-down',None)],'S3B-PH-SM4-TB.pdf'))
    parts.append(part('BT1','',cell[0],[(1,'Protected +','PACK_POS'),(2,'Return','GND')],cell[1]))
    parts.append(part('RT1','','103JT-025',[(1,'T','PACK_TS'),(2,'Return','GND')],'Semitec-JT-v2.pdf'))
    defs={};libname='Pack_'+kind
    sid=sch['draw_parts'](dict(parts=parts,title=cell[0]+'  /  internal contact board',notes=['K1 through K4 are exposed on the underside. All pouch and temperature connections are inside the closed housing.',
        'Selective hard gold wipe areas. Keep paste, solder and open vias off the four contact surfaces.',
        'K4 is floating on the slim board.' if kind=='slim' else 'K4 connects to pack ground by copper on this board.']),name,name,rid,defs,libname,dst)
    sheet=dst/(name+'.kicad_sch');raw=sheet.read_text();sheet_id=re.search(r'\(uuid ([\w-]+)\)',raw)[1]
    sheet.write_text(raw.replace('/'+rid+'/'+sid,'/'+sheet_id).replace('4 · S31 study R1','Battery V2'))
    (dst/(libname+'-v2.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(defs.values())+')\n')
    pcb=dst/(name+'.kicad_pcb');b=k.LoadBoard(str(pcb))
    for f in b.GetFootprints():
        f.SetPath(k.KIID_PATH('/'+sch['uid'](name+'/component/'+f.GetReference())))
    k.SaveBoard(str(pcb),b)
(dst/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name "Pack_{s}")(type "KiCad")(uri "${{KIPRJMOD}}/Pack_{s}-v2.kicad_sym")(options "")(descr ""))' for s in ('jauch','adafruit','slim'))+')\n')
