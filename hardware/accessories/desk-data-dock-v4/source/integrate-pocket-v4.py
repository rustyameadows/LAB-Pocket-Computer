"""Create a versioned copy of the complete locked schematic with the USB ECO."""
import re
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

root=Path(__file__).resolve().parents[1]
locked=root.parents[1]/'rev-4/locked-40-r1/40'
pocket=root/'pocket'
pocket.mkdir(exist_ok=True)
old='LAB-40-locked-r1'
new='LAB-40-data-dock-v4'
locked_parent='${KIPRJMOD}/../../../rev-4/locked-40-r1/'
instance='ec6d7ae4-c062-4146-93c6-84618f0fbb9a'
root_id='b147579f-4c35-5a31-b531-cca78c50f708'
def uid(name):
    return str(uuid5(NAMESPACE_URL,'lab-pocket-eco/'+name))

renets={
    'J1':{'USB_D_P':'NATIVE_DP','USB_D_N':'NATIVE_DM'},
    'D22':{'USB_D_P':'NATIVE_DP','USB_D_N':'NATIVE_DM'},
    'U11':{'VBUS':'CHARGE_IN','USB_HIGH_CURRENT':'CHG_EN2'},
    'C18':{'VBUS':'CHARGE_IN'},
    'U12':{'VBUS':'CHARGE_IN'},
    'R34':{'VBUS':'CHARGE_IN'},
    'C41':{'VBUS':'CHARGE_IN'}
}
seen=set()
def patch_symbol(match):
    text=match.group()
    ref=re.search(r'\(property "Reference" "([^"]+)',text)[1]
    for source,target in renets.get(ref,{}).items():
        search=f'(global_label "{source}"'
        assert search in text,(ref,source)
        text=text.replace(search,f'(global_label "{target}"')
        seen.add((ref,source))
    if ref=='U11':
        prefix='(global_label "GND" (shape bidirectional) (at 208.28 85.09 '
        assert text.count(prefix)==1
        text=text.replace(prefix,prefix.replace('GND','CHG_EN1'))
    if ref=='U2':
        for y,net in [(128.27,'RP_SUSPEND'),(130.81,'RP_NATIVE_N'),(133.35,'RP_DOCK_N')]:
            mark=rf'\(no_connect \(at 119.38 {y}\) \(uuid [^)]+\)\)'
            wire=f'(wire (pts (xy 119.38 {y}) (xy 123.19 {y})) (stroke (width 0) (type default)) (uuid {uid(net+"wire")}))'
            label=f'(global_label "{net}" (shape bidirectional) (at 123.19 {y} 0) (effects (font (size .9 .9)) (justify left)) (uuid {uid(net+"label")}))'
            text,count=re.subn(mark,wire+'\n'+label,text)
            assert count==1,net
    return text

for file in sorted(locked.glob('*.kicad_sch')):
    s=file.read_text()
    s=re.sub(r'^\(symbol \(lib_id .*?(?=^\(symbol \(lib_id |\Z)',patch_symbol,s,flags=re.S|re.M)
    s=s.replace(old,new).replace('${KIPRJMOD}/../',locked_parent)
    if file.stem==old:
        child='(sheet (at 400 341) (size 167 17) (stroke (width .25)(type default)) (fill (type none)) '+f'(uuid {instance}) (property "Sheetname" "Dock power and native USB selection" (at 400 339 0) (effects (font (size 1.1 1.1)) (justify left))) (property "Sheetfile" "{new}-interface.kicad_sch" (at 400 360 0) (effects (font (size 1.1 1.1)) (justify left))) (instances (project "{new}" (path "/{root_id}" (page "31")))))'
        s=s.replace('(embedded_fonts no))',child+'\n(embedded_fonts no))')
        assert child in s
    (pocket/file.name.replace(old,new)).write_text(s)
assert seen=={(ref,n) for ref,v in renets.items() for n in v}
eco_name='LAB-pocket-dock-interface-v4'
eco=(root/'electrical'/(eco_name+'.kicad_sch')).read_text()
eco=re.sub(r'\(instances \(project "'+eco_name+r'" \(path "/[^"]+"',f'(instances (project "{new}" (path "/{root_id}/{instance}"',eco)
(pocket/(new+'-interface.kicad_sch')).write_text(eco)

s=(locked/(old+'.kicad_pro')).read_text().replace(old,new)
(pocket/(new+'.kicad_pro')).write_text(s)
# Keep symbol default document paths identical in the library and cached sheets.
library='LAB-40-locked-parts-dock-v4.kicad_sym'
(pocket/library).write_text((locked.parent/'libraries/LAB-r1.kicad_sym').read_text().replace('${KIPRJMOD}/../',locked_parent))
for table,tag,typ,uri in [('fp-lib-table','LAB-Dock-v4','KiCad','../electrical/LAB-Dock-v4.pretty'),('sym-lib-table','LABDock','KiCad','../electrical/LABDock.kicad_sym')]:
    original=(locked/table).read_text().strip()
    original=original.replace('${KIPRJMOD}/../',locked_parent).replace('${KIPRJMOD}/S31_',locked_parent+'40/S31_').replace('${KIPRJMOD}/Shell40-',locked_parent+'40/Shell40-')
    original=original.replace(locked_parent+'libraries/LAB-r1.kicad_sym','${KIPRJMOD}/'+library)
    (pocket/table).write_text(original[:-1]+f' (lib (name "{tag}")(type "{typ}")(uri "${{KIPRJMOD}}/{uri}")(options "")(descr "")))\n')
