"""Create native KiCad sheets from the routed deck's component and pin map."""
import json,math,runpy
from pathlib import Path
globals().update(runpy.run_path(str(Path(__file__).with_name('design-r2.py'))))
q=json.dumps
def effects(size=1,align='',hide=False):
 return f'(effects (font (size {size} {size})) '+(f'(justify {align}) ' if align else '')+('(hide yes)' if hide else '')+')'
def prop(k,v,x,y,h=False):return f'(property {q(k)} {q(v)} (at {x:.3f} {y:.3f} 0) {effects(1,hide=h)})'
def poly(points,fill='none'):
 return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in points)+f') (stroke (width .22)(type default)) (fill (type {fill})))'
def graphic(k,w,h):
 if k=='Key':return poly([(-w,0),(-2,0),(1.6,2.2)])+poly([(2,0),(w,0)])
 if k=='C':return poly([(-w,0),(-.8,0)])+poly([(-.8,-2),(-.8,2)])+poly([(.8,-2),(.8,2)])+poly([(.8,0),(w,0)])
 if k=='Diode':return poly([(-w,0),(-1.5,0)])+poly([(-1.5,-2),(-1.5,2)])+poly([(-1.5,0),(1.5,1.8),(1.5,-1.8),(-1.5,0)],'outline')+poly([(1.5,0),(w,0)])
 return f'(rectangle (start {-w} {h})(end {w} {-h})(stroke (width .23)(type default))(fill (type background)))'
def shape(kind,p):
 simple=kind in ('Key','Diode','R','C');w=2.54 if simple else 12.70 if kind=='MCU' else 7.62
 half=(len(p)+1)//2;h=1.0 if kind=='R' else (half+1)*1.27
 out=f'(symbol "{kind}" (pin_names (offset .55)'+(' (hide yes)' if simple else '')+') (in_bom yes)(on_board yes)'+prop('Reference','U',0,h+2)+prop('Value',kind,0,h+4)+f'(symbol "{kind}_0_1" '+graphic(kind,w,h)+f')(symbol "{kind}_1_1"'
 pins=[]
 for i,(pin,label,role) in enumerate(p):
  left=i<half;x=(-1 if left else 1)*(w+2.54);y=0 if simple else h-(i%half+1)*2.54
  pins.append((pin,x,y,left))
  out+=f'(pin {role} line (at {x:.3f} {y:.3f} {0 if left else 180})(length 2.54)(name {q(label)} {effects(.85)})(number {q(pin)} {effects(.72)}))'
 return out+'))',pins,(2 if simple else h)
syms={k:shape(k,v) for k,v in types.items()}
(ec/'Deck-r2.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(v[0] for v in syms.values())+')\n')
(ec/'sym-lib-table').write_text('(sym_lib_table (version 7)(lib (name "Deck")(type "KiCad")(uri "${KIPRJMOD}/Deck-r2.kicad_sym")(options "")(descr "")))\n')
(ec/'fp-lib-table').write_text('(fp_lib_table (version 7)(lib (name "Deck-r2")(type "KiCad")(uri "${KIPRJMOD}/Deck-r2.pretty")(options "")(descr "")))\n')
ids={k:uid('sheet/'+k) for k in ('power','keys','pixels','edges','core','bypass')}
titles={'power':'USB controller, dock power and carrier hardware','keys':'20-key diode-isolated matrix','pixels':'20 SK6805 front indicator pixels','edges':'Rear perimeter pixels','core':'RP2040, flash and 12 MHz clock','bypass':'Local supply bypass capacitors'}
for group,title in titles.items():
 main=group=='power'
 stem=name if main else name+'-'+group
 path='/'+ids['power']+('' if main else '/'+ids[group])
 elements=[];used={}
 def note(x,y,v,size=1.5):
  elements.append(f'(text {q(v)} (at {x} {y} 0){effects(size,"left")}(uuid {uid(stem+v)}))')
 note(18,14,title,2.6)
 if main: note(18,22,'USB and dock each feed SYS5 through a Schottky diode. BOOT plus USB insertion selects the onboard ROM loader.')
 elif group=='keys':note(18,22,'Press connects a column to a diode anode. Cathodes share a row. CircuitPython enables the scan pull-ups.')
 elif group=='pixels':note(18,22,'Key numbers follow the front view. Pixel data snakes across each row and then continues to the rear string.')
 elif group=='edges':note(18,22,'The front string operates with all six rear pixels omitted. Populate rear pixels in signal order for partial builds.')
 for idx,p in enumerate(v for v in parts if v.sheet==group):
  if group=='core':
   if p.kind=='MCU': x,y=72,102
   else: x=186+95*((idx-1)%3);y=46+48*((idx-1)//3)
  elif group=='bypass':x=45+85*(idx%4);y=48+52*(idx//4)
  elif group in ('keys','pixels','edges'):
   num=int(''.join(c for c in p.ref if c.isdigit()))-(21 if group=='edges' else 1)
   row,col=divmod(num,5 if group!='edges' else 3)
   x=42+78*col;y=42+56*row+(25 if p.kind in ('Diode','C') else 0)
  else:x=40+83*(idx%5);y=53+39*(idx//5)
  x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
  sym,pins,h=syms[p.kind];used[p.kind]=sym.replace(f'(symbol "{p.kind}"',f'(symbol "Deck:{p.kind}"',1)
  doc='${KIPRJMOD}/../references/'+p.doc if p.doc else ''
  bom='no' if p.kind in ('Dock','Post') else 'yes'
  elements.append(f'(symbol (lib_id "Deck:{p.kind}")(at {x:.3f} {y:.3f} 0)(unit 1)(in_bom {bom})(on_board yes)(uuid {uid(p.ref)})'+prop('Reference',p.ref,x,y-h-4.0)+prop('Value',p.value,x,y-h-2.1)+prop('Footprint',p.fp,x,y,True)+prop('Datasheet',doc,x,y,True)+f'(instances (project "{name}" (path "{path}" (reference "{p.ref}")(unit 1)))))')
  for pin,dx,dy,left in pins:
   xx,yy=x+dx,y-dy;net=p.nets[pin];key=p.ref+pin;ex=xx+(-2.54 if left else 2.54)
   if net is None:
    elements.append(f'(no_connect (at {xx:.3f} {yy:.3f})(uuid {uid(key+"nc")}))')
    continue
   elements+=[f'(wire (pts (xy {xx:.3f} {yy:.3f})(xy {ex:.3f} {yy:.3f}))(stroke (width 0)(type default))(uuid {uid(key+"w")}))',f'(global_label {q(net)} (shape bidirectional)(at {ex:.3f} {yy:.3f} {180 if left else 0}) {effects(.90,"right" if left else "left")}(uuid {uid(key+"l")}))']
 if main:
  for i,g in enumerate(('keys','pixels','edges','core','bypass')):
   x=22+(i%3)*131;y=236+24*(i//3)
   elements.append(f'(sheet (at {x} {y})(size 113 13)(stroke (width .25)(type default))(fill (type none))(uuid {ids[g]})'+prop('Sheetname',titles[g],x+56,y-2)+prop('Sheetfile',name+'-'+g+'.kicad_sch',x+56,y+15)+f'(instances (project "{name}" (path "/{ids["power"]}" (page "{i+2}")))))')
 (ec/(stem+'.kicad_sch')).write_text(f'(kicad_sch (version 20250114)(generator eeschema)(uuid {ids[group]})(paper "A3")(title_block (title {q(title)})(rev "Key Deck R2"))\n(lib_symbols '+'\n'.join(used.values())+')\n'+'\n'.join(elements)+')\n')
