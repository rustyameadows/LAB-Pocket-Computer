"""Illustrate the PCB placements and a physical slice of the carrier from the revision files."""
from pathlib import Path
from xml.sax.saxutils import escape
import ctypes as c,json,sys,runpy
repo,out=[Path(a).resolve() for a in sys.argv[1:]]
root=repo/'hardware/rev-4'
db=json.loads((out/'validation/physical-placement-r3.json').read_text())
parent=json.loads((root/'top-switch-sd-r2/validation/placement-r2.json').read_text())
contact=json.loads((root/'battery-cartridge-r7/validation/contact-datums-r7.json').read_text())
g=runpy.run_path(str(root/'battery-cartridge-r7/source/geometry-r7.py'))
carrier=g['load'](out/'mechanical/screen-carrier-installed-r3.stl')
W,H=1296,738
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">']
ink='#1c3832';muted='#48645d';gold='#efbc62';board='#294b41'
def rect(x,y,w,h,col,r=0,stroke='none',sw=0):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')
def circ(x,y,r,col):
    svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>')
def txt(x,y,s,size=15,color=ink,bold=False):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-family="DejaVu Sans" font-weight="{650 if bold else 400}">{escape(s)}</text>')
def poly(p,col):
    svg.append('<polygon fill="'+col+'" points="'+' '.join(f'{x:.3f},{y:.3f}' for x,y in p)+'"/>')
rect(0,0,W,H,'#f6f6f1');txt(34,48,'Pocket 4-inch  /  M2 mounting',33,ink,True)
txt(34,79,'Five threaded posts locate the carrier and battery. Six springs carry power, temperature and data.',17,muted)
for rear,xx,title,caption in [(False,36,'Display carrier','LCD lifted  ·  three M2 sites'),(True,346,'Rear PCB','Pack lifted  ·  two M2 sites')]:
    txt(xx,126,title,23,ink,True);txt(xx,150,caption,14,muted)
    S=3.21; yy=173
    def to(x,y):return (xx+(141-x if rear else x-61)*S,yy+(y-28.235)*S)
    rect(xx,yy,80*S,163.765*S,board,2*S)
    for ref,row in db.items():
        if row['rear']!=rear or ref in ('H41','H42','H43','H901','H902') or ref in {i['host'] for i in contact}:continue
        x,y=row['xy']; col='#566c62'
        if ref not in parent:
            a,b,A,B=row['bounds']; poly([to(a,b),to(A,b),to(A,B),to(a,B)],col);continue
        d=parent[ref];ox,oy=d['xy']
        dx=141-x-ox;dy=y-28.235-oy
        pts=[to(141-(u+dx),28.235+v+dy) for u,v in d['polygon']]
        if ref.startswith('SW') or ref in ['J1','J3','J4','J5','J801','J802']:col='#a2a89d'
        if ref in ['LS1','LS2']:col='#81928a'
        poly(pts,col)
    if not rear:
        sub=[]
        for loop in carrier.slice(4.015).to_polygons():
            p=[to(x,y) for x,y in loop]; sub.append('M'+' L'.join('%.2f %.2f'%xy for xy in p)+'Z')
        svg.append('<path fill="#e2ab86" fill-rule="evenodd" d="'+' '.join(sub)+'"/>')
    for ref in (['H901','H902'] if rear else ['H41','H42','H43']):
        x,y=to(*db[ref]['xy']);circ(x,y,2.175*S,'#ecebe0');circ(x,y,1.03*S,'#30443c')
    if rear:
        for a in contact:
            x,y=to(*db[a['host']]['xy']);rect(x-2.2,y-4.2,4.4,8.4,gold,1)
txt(658,126,'How the pack connects',23,ink,True);txt(658,152,'Section across the contact row, installed',15,muted)
x0=690; scale=23; Y=329
# Vertically enlarged functional section. Terminal lands are flush with the underside.
for y,h,col in [(Y,28,board),(Y-45,11,'#375f51')]:rect(x0-6,y,scale*19.2+12,h,col,1)
for n,row in enumerate(contact):
    x=x0+(row['pack_x']+9.6)*scale
    rect(x-1.125*scale,Y-35.4,2.25*scale,1.35,gold)
    svg.append(f'<path d="M{x-16},{Y-1} Q{x-11},{Y-1} {x-8},{Y-14} Q{x-5},{Y-34.5} {x+2},{Y-34.5} Q{x+8},{Y-34.5} {x+11},{Y-28}" fill="none" stroke="{gold}" stroke-width="4.4"/>')
    txt(x-13,Y+54,['SDA','BAT+','TEMP','GND','RATE','SCL'][n],12,ink,True)
txt(680,208,'Sealed battery pack',18,ink,True);txt(680,233,'Cell leads terminate inside on the small terminal PCB.',15,muted)
txt(680,261,'Gold lands on pack',14,muted)
txt(681,421,'Spring free height 1.70 mm   /   installed height 1.50 mm',15,muted)
txt(681,446,'Two screws clamp the pack. Each spring supplies its own contact force.',14,muted)
rect(658,484,602,1,'#ccd4ca')
txt(658,530,'What changes on the outside',21,ink,True)
txt(658,570,'The paired pill feet stay on the screw centers.',16)
txt(658,597,'Each pocket is 6.0 × 3.2 mm for the 3.0 mm screw head.',16)
txt(658,636,'The screen still sits 3.15 mm above the front PCB face.',16)
txt(658,667,'Carrier shown in peach for visibility. Contact section is schematic.',13,muted)
svg.append('</svg>');filename=out/'review/LAB-40-mounts-and-contacts-r3.svg';filename.write_text('\n'.join(svg))
lib=c.CDLL('librsvg-2.so.2');cairo=c.CDLL('libcairo.so.2')
def func(lib,name,restype,*types):
    f=getattr(lib,name);f.restype=restype;f.argtypes=types;return f
P,I,S=c.c_void_p,c.c_int,c.c_char_p
surface=func(cairo,'cairo_image_surface_create',P,I,I,I)(0,W,H)
ctx=func(cairo,'cairo_create',P,P)(surface)
img=func(lib,'rsvg_handle_new_from_file',P,S,P)(bytes(filename),None)
assert img and func(lib,'rsvg_handle_render_cairo',I,P,P)(img,ctx)
assert func(cairo,'cairo_surface_write_to_png',I,P,S)(surface,bytes(filename.with_suffix('.png')))==0
