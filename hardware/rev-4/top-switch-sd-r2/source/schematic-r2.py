"""Create the matching schematic, reusing the released host hierarchy and library definitions."""
from pathlib import Path
import re,sys,shutil,uuid
repo,out=map(lambda s:Path(s).resolve(),sys.argv[1:3])
old='LAB-40-locked-r1';new='LAB-40-top-switch-r2'
root=repo/'hardware/rev-4/locked-40-r1';base=root/'40';dest=out/'layout'
def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'lab-pocket/sd-switch/r2/'+name))
def field(tag,val):return f'(property "{tag}" "{val}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
pins=[('9','DAT2',10.16),('1','DAT3/CS',7.62),('2','CMD',5.08),('4','VDD',2.54),('5','CLK',0),('6','VSS2',-2.54),('7','DAT0',-5.08),('8','DAT1',-7.62),('3','VSS1',-10.16),('11','CD',-12.7),('10','WP',-7.62),('SH','SHIELD',-12.7)]
sym=['(symbol "SD102" (pin_names (offset 0.635)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
 '(property "Reference" "J" (at 0 17.78 0) (effects (font (size 1.27 1.27))))',
 '(property "Value" "SD102" (at 0 15.24 0) (effects (font (size 1.27 1.27))))',
 field('Footprint','LAB-study-r1:Xunpu_SD-102-study-r1'),field('Datasheet',''),field('Description','Full-size push-pull SD socket with card detect and write-protect switch'),
 '(symbol "SD102_0_1" (rectangle (start -19.05 13.97) (end 16.51 -15.24) (stroke (width 0.254) (type default)) (fill (type background))))','(symbol "SD102_1_1"']
for n,name,py in pins:
 right=n in ('10','SH');pt='power_in' if n in ('3','4','6') else 'passive'
 sym.append(f'(pin {pt} line (at {20.32 if right else -22.86} {py} {180 if right else 0}) (length 3.81) (name "{name}" (effects (font (size 1.1 1.1)))) (number "{n}" (effects (font (size 1.1 1.1)))))')
sym='\n'.join(sym+['))'])
(dest/'PocketStorage-r2.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+sym+'\n)\n')
for p in sorted(base.glob('*.kicad_sch')):
 if p.name.endswith('-gps.kicad_sch'):continue
 s=p.read_text().replace(old,new)
 if p.stem==old:s='\n'.join(l for l in s.split('\n') if '-gps.kicad_sch' not in l)
 if p.stem.endswith('user-compute'):
  rows=[]
  for l in s.split('\n'):
   if any(f'(wire (pts (xy 119.38 {y}) (xy 123.19' in l for y in ['87.63','90.17']):continue
   if l.startswith('(global_label "RP_TX_TO_GPS"'):l=f'(no_connect (at 119.38 87.63) (uuid {uid("GPIO4 NC")}))'
   if l.startswith('(global_label "GPS_TX_TO_RP"'):l=f'(no_connect (at 119.38 90.17) (uuid {uid("GPIO5 NC")}))'
   rows.append(l)
  s='\n'.join(rows)
 if p.stem.endswith('panel-storage'):
  s=s.replace('(lib_symbols','(lib_symbols\n'+sym.replace('(symbol "SD102"','(symbol "PocketStorageR2:SD102"',1),1)
  rows=[]
  for l in s.split('\n'):
   if l.startswith('(symbol (lib_id') and ('"Reference" "J3"' in l or '"Reference" "J4"' in l):
    ext='"Reference" "J4"' in l
    mpn,code,fp,pdf=('SD-102','C266602','LAB-study-r1:Xunpu_SD-102-study-r1','Xunpu-SD-102-drawing-r1.pdf') if ext else ('104031-0811','C585350','Connector_Card:microSD_HC_Molex_104031-0811','Molex-104031-0811-drawing-r1.pdf')
    if ext:l=l.replace('(lib_id "Connector:Micro_SD_Card_Det2")','(lib_id "PocketStorageR2:SD102")')
    for prop,val in [('Value',mpn+' / '+code),('MPN',mpn),('Footprint',fp),('Datasheet','${KIPRJMOD}/../references/'+pdf)]:
     l=re.sub(r'(\(property "'+prop+r'" )"[^"]*"',lambda m:m[1]+'"'+val+'"',l)
    l=l.replace('(instances ',field('LCSC',code)+'(instances ',1)
   rows.append(l)
  s='\n'.join(rows);end=s.rfind(')');s=s[:end]+f'(no_connect (at 259.08 162.56) (uuid {uid("J4 WP NC")}))\n'+s[end:]
 (dest/p.name.replace(old,new)).write_text(s)
# Preserve references to the same revisioned manufacturer artwork and 3D libraries.
for p in base.glob('*.kicad_sym'):shutil.copy2(p,dest/p.name)
tab=(base/'sym-lib-table').read_text().strip()[:-1]+' (lib (name "PocketStorageR2")(type "KiCad")(uri "${KIPRJMOD}/PocketStorage-r2.kicad_sym")(options "")(descr "")))\n'
(dest/'sym-lib-table').write_text(tab)
(dest/'fp-lib-table').write_text((base/'fp-lib-table').read_text().strip()[:-1]+' (lib (name "LAB-study-r1")(type "KiCad")(uri "${KIPRJMOD}/LAB-study-r1.pretty")(options "")(descr "")))\n')
oldstudy=repo/'hardware/rev-4/side-ports-sd-study-r1'
shutil.copytree(oldstudy/'layout/LAB-study-r1.pretty',dest/'LAB-study-r1.pretty',dirs_exist_ok=True)
(out/'references').mkdir(exist_ok=True)
for p in (oldstudy/'references').glob('*.pdf'):shutil.copy2(p,out/'references'/p.name)
for name in ['libraries','LAB-Battery.pretty','LAB-Locked.pretty','shell-r1.3dshapes','datasheets']:
 link=out/name
 target=Path('..')/root.name/name if out.parent==root.parent else root/name
 if not link.exists() and not link.is_symlink():link.symlink_to(target,target_is_directory=True)
