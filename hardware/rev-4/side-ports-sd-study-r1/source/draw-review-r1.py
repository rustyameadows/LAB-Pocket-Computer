"""Draw the decision views from the R1 KiCad footprint coordinates."""
from pathlib import Path
from html import escape
import sys,json
o=Path(sys.argv[1]);d=json.loads((o/'validation/placement-data-r1.json').read_text());v=[]
def emit(t):v.append(t)
def rect(x,y,w,h,f,stroke='none',sw=0,rx=0,more=''):
 emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{stroke}" stroke-width="{sw}" {more}/>')
def line(x,y,X,Y,c,w=1,dash=''):
 emit(f'<path d="M{x},{y} L{X},{Y}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash or "none"}"/>')
def word(x,y,s,z=16,c='#21312d',weight=400,anchor='start'):
 emit(f'<text x="{x}" y="{y}" fill="{c}" font-family="Lato, sans-serif" font-size="{z}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
def poly(points,fill,stroke='none',sw=0):
 pts=' '.join(f'{x:.3f},{y:.3f}' for x,y in points)
 emit(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>')
def circ(x,y,r,f,c='none',w=0):
 emit(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{c}" stroke-width="{w}"/>')
def scale(x,y,s):emit(f'<g transform="translate({x},{y}) scale({s})">')
def close():emit('</g>')
ink='#263831';light='#d6dfd6';board='#30463e';gold='#eab960';rust='#ac552e';green='#17674f'
emit('<svg xmlns="http://www.w3.org/2000/svg" width="1470" height="1010" viewBox="0 0 1470 1010"><title>Four-inch LAB Pocket side ports and SD cartridge placement</title>')
rect(0,0,1470,1010,'#f5f4ed')
word(54,67,'LAB Pocket',43,ink,750);word(282,66,'Cartridge & side ports',38,ink,400)
word(1416,62,'4-INCH   /   PLACEMENT R1',16,green,700,'end');line(54,91,1416,91,'#b7c2b9',1.4)
word(55,132,'Rear face',24,ink,700);word(767,132,'Under the display',24,ink,700)
def pcb_entry(r,front=False):
 pts=d[r]['polygon']; pts=[(80-x,y) if front else (x,y) for x,y in pts]
 if r.startswith(('U','Q','L')):fill='#192923' if not front else '#a2b1a5'
 elif r.startswith(('C','R','D')):fill='#819185' if not front else '#bfcbc0'
 else:fill='#64796b' if not front else '#9eafa2'
 poly(pts,fill)
# Main rear, board and actual components. Sketch shows the external battery footprint.
ox,oy,sc=116,203,4.46
scale(ox,oy,sc);rect(0,0,80,163.765,board,'#20362c',.4,2)
for r,p in d.items():
 if p['side']=='rear' and r not in ('J4','LS2','LS1','U701','J5','J801','J802','J1','SW21','MK1','MK2','MK3','MK4') and not r.startswith('LED'):
  pcb_entry(r)
for r in ['MK1','MK2','MK3','MK4']:
 if r not in d:continue
 x,y=d[r]['xy'];rect(x-1.2,y-2.1,2.4,3.25,'#a8b2a3','#1c2a24',.15,.25);circ(x,y,.38,'#26362e')
for r in [a for a in d if a.startswith('LED') and d[a]['side']=='rear']:
 x,y=d[r]['xy'];rect(x-2.5,y-2.5,5,5,'#dfded1','#182922',.18,.28);circ(x,y,1.47,'#bcba9d')
# Camera flex and SJ-43515TS right-edge audio.
rect(7.2,33.2,3.6,13.6,'#12251e','#7b8e7f',.25,1.7);rect(9,37.75,28.0,4.5,'#a47545');rect(35.7,35.7,8.6,8.6,'#1b2321','#af8859',.26,.8);circ(40,40,3.12,'#14251f','#82948d',.35);circ(39.8,39.9,1.35,'#28405a')
for r in ['LS2','LS1']:
 x,y=d[r]['xy'];rect(x-8.75,y-6.1,17.5,12.2,'#bac2b8','#1f3029',.22,1.2);rect(x-7.5,y-4.85,15,9.7,'#81938a','none',0,1)
 for i in range(7):line(x-6.2+i*2.05,y-3.45,x-6.2+i*2.05,y+3.45,'#5b7066',.32)
rect(33.85,.55,12.3,15.58,'#bac3b7','#1c2a25',.25,.6);rect(36.5,1.25,7.0,5.2,'#dec69a','none',0,.6);word(40,12.3,'GNSS',1.9,'#245143',700,'middle')
rect(71.3,1.,8.2,9.1,'#7c9187','#24352e',.22,.5);rect(77.5,3.25,2.5,4.8,'#23362c','none',0,.3)
rect(58.8,32.3,21.2,8.9,'#60756d','#192923',.25,.6);rect(77.8,33.6,2.2,6.3,'#25362e');word(68.1,37.6,'AUDIO IN',1.9,'#eef1e6',700,'middle')
# Card and shield, projected from Xunpu sheet 1. Exposed end has square free-edge corners.
rect(6.4,-6.35,24,32,'#28332e','#101d17',.28,.55);line(7.9,-3.8,28.8,-3.8,'#b5c2ac',.24);word(18.4,2.45,'SD',2.7,'#efefe2',700,'middle')
poly([(5.25,4.65),(31.7,4.65),(31.7,29.65),(7.45,29.65),(7.45,24.65),(5.25,22.35)],'#c5cec4','#20372c',.28)
for t in d['J4']['pads']:
 x,y=t['xy']
 if t['n'].isdigit():rect(x-.32,y-.48,.64,.96,'#d0b376')
rect(11.2,8,14.4,1.25,'#819489','none',0,.35);word(18.4,18.0,'SD-102',2.4,'#445d50',700,'middle')
# Actual pack silhouette shown as a load envelope, without assuming one texture.
rect(8.3,45.765,63.4,98,'#b8caba','#dde4d8',.30,4)
for y in (50.56,138.96):
 rect(37,y-1.48,6,2.96,'#9eafa1','none',0,1.47)
word(40,91,'Battery pack',3.2,'#435e50',700,'middle');word(40,96,'R7 base footprint',2.15,'#4d6a5a',400,'middle')
for ref in ('J801','J802'):
 x,y=d[ref]['xy'];rect(x-2.7,y-6.3,5.4,12.6,'#e3cf9f','#352f24',.25,.35)
 for j in range(10):line(x-1.55,y-4.5+j,x+1.55,y-4.5+j,'#a98a51',.24)
 edge=.73 if ref=='J801' else 79.27;line(edge,y-5.6,edge,y+5.6,'#755634',.68)
rect(35.1,155.7,9.8,7.9,'#bdc4b9','#1e3228',.25,1);rect(36.6,161.4,6.8,1.5,'#2a3e33','none',0,.65)
close()
# Dimension beside the exposed edge.
ax=ox+6.4*sc;ay=oy-6.35*sc;line(81,ay,ax-5,ay,rust,1);line(81,oy,ox-3,oy,rust,1);line(87,ay,87,oy,rust,1.4);word(82,ay-8,'6.35 mm',15,rust,700)
# Labels extend onto the page beside the board.
def call(x,y,X,Y,title,sub=None):
 cx,cy=ox+x*sc,oy+y*sc
 line(cx,cy,X-16,Y-5,'#70877a',1.1);circ(cx,cy,2.3,'#789281');word(X,Y,title,16,ink,700)
 if sub:word(X,Y+21,sub,14,'#516358')
call(30.3,7.4,523,208,'Full-size SD','Slides out through the top')
call(62.9,24.4,523,308,'Speaker pair','Shared horizontal centerline')
call(75.4,37,523,377,'Audio input','Right edge')
call(76.7,59.26,523,470,'Expansion B','Opposite A at 59.265 mm')
word(68,oy+59.265*sc+5,'A',20,'#73582d',700)
call(23,155.5,523,865,'Former SD bays','Both bottom sockets removed')
# Front cutaway of top 82 mm. Coordinates mirror those in the rear view.
fx,fy,fs=827,189,5.8
scale(fx,fy,fs);rect(0,0,80,83.1,'#cfd9cd','#708779',.35,2)
for r,p in d.items():
 if p['side']=='front' and p['xy'][1]<81 and r!='J3':pcb_entry(r,True)
rect(2.585,2.585,74.83,78.98,'none','#58766b',.30,.55,'stroke-dasharray="1.1 .8"')
rect(29.65,61.55,20.6,18.9,'#a88556','none',0,.9)
rect(35.3,38.2,34,3.7,'#b39167','none',0,.5)
for rr in ['H41','H42','H43']:
 x,y=d[rr]['xy'];circ(80-x,y,2,'#c9bea1','#677e6e',.2);circ(80-x,y,.85,'#596b5e')
rect(4.30,52.95,15,11.,'#294c40','none',0,.4)
rect(8.30,52.52,11.40,11.95,'#c8cec3','#243e30',.23,.38)
word(14.,59.35,'µSD',2.35,ink,700,'middle')
line(3.3,58.5,6.3,58.5,'#f2ce81',.62)
poly([(6.3,58.5),(5.38,57.94),(5.38,59.06)],'#f2ce81')
line(4.04,49.4,4.04,67.0,'#689d8e',.22,'1 .9')
close()
word(828,168,'Front view  ·  glass and carrier lifted for access',16,'#53675b')
line(811,fy+58.5*fs,fx+4.1*fs,fy+58.5*fs,rust,1.4);word(803,fy+58.5*fs+4,'IN',15,rust,700,'end')
word(828,706,'The seated card stays inside the panel outline.',18,ink,700)
word(828,734,'Insert the internal card before bonding the LCD.',17,'#53675b')
line(826,766,1382,766,'#b7c2b9',1)
word(828,805,'Clearance above the internal socket',19,ink,700)
rect(830,895,240,12,'#425c4d');rect(830,830,240,7,'#9eaea3')
rect(880,868,121,27,'#c0c7bc','#526858',1,3);word(940,888,'microSD',14,ink,700,'middle')
line(1044,837,1044,868,rust,1.3);line(1039,837,1049,837,rust,1.3);line(1039,868,1049,868,rust,1.3)
word(1087,840,'Panel underside',15,ink)
word(1087,866,'1.73 mm nominal air gap',16,green,700)
word(1087,899,'PCB front face',15,ink)
line(54,954,1416,954,'#b7c2b9',1.25);word(54,984,'80 × 163.765 mm PCB   ·   Existing 4-inch display and battery mounting datums',15,'#53675b')
word(1416,984,'UNROUTED  /  MECHANICAL REVIEW',14,green,700,'end')
emit('</svg>')
target=o/'review/LAB-40-side-SD-fit-r1.svg';target.write_text('\n'.join(v))
# Rasterize with librsvg/cairo directly; this also runs on a headless KiCad host.
from ctypes import CDLL, c_void_p, c_int, c_char_p
svg=CDLL('librsvg-2.so.2');cairo=CDLL('libcairo.so.2')
def bind(lib,name,ret,*args):
 fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args;return fn
surface=bind(cairo,'cairo_image_surface_create',c_void_p,c_int,c_int,c_int)(0,1470,1010)
ctx=bind(cairo,'cairo_create',c_void_p,c_void_p)(surface)
handle=bind(svg,'rsvg_handle_new_from_file',c_void_p,c_char_p,c_void_p)(bytes(target),None)
assert handle and bind(svg,'rsvg_handle_render_cairo',c_int,c_void_p,c_void_p)(handle,ctx)
assert bind(cairo,'cairo_surface_write_to_png',c_int,c_void_p,c_char_p)(surface,bytes(target.with_suffix('.png')))==0
