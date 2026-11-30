"""Draw a rear assembly and two rear PCB comparisons from KiCad placement data."""
from html import escape
from pathlib import Path
from xml.sax.saxutils import quoteattr
import ctypes as c
import sys, json, math
repo, out = (Path(p) for p in sys.argv[1:3])
old = json.loads((repo/'hardware/rev-4/side-ports-sd-study-r1/validation/placement-data-r1.json').read_text())
new = json.loads((out/'validation/placement-r2.json').read_text())
ink, muted, teal = '#19382f', '#53695f', '#18694f'
board, paper, line = '#28443b', '#f7f7f1', '#c3cfc3'
v=[]
def add(tag, **attrs):
    v.append('<'+tag+' '+' '.join(k.replace('_','-')+'='+quoteattr(str(a)) for k,a in attrs.items())+'/>')
def rect(x,y,w,h,fill,r=0,stroke='none',sw=0):
    add('rect',x=x,y=y,width=w,height=h,rx=r,fill=fill,stroke=stroke,stroke_width=sw)
def segment(x,y,X,Y,color,w):
    add('line',x1=x,y1=y,x2=X,y2=Y,stroke=color,stroke_width=w)
def dot(x,y,r,fill,stroke='none',sw=0):
    add('circle',cx=x,cy=y,r=r,fill=fill,stroke=stroke,stroke_width=sw)
def poly(coords,fill,stroke='none',sw=0):
    add('polygon',points=' '.join(f'{x:.3f},{y:.3f}' for x,y in coords),fill=fill,stroke=stroke,stroke_width=sw,stroke_linejoin='round')
def txt(x,y,t,size=16,color=ink,weight=400,anchor='start'):
    v.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(t)}</text>')
def call(x,y,X,Y,msg):
    segment(x,y,X-8,Y-5,'#668974',1);dot(x,y,2.4,'#8bb198')
    txt(X,Y,msg,15,ink,600)
def window(data,x,y,scale,top,bottom):
    v.append(f'<svg x="{x}" y="{y}" width="{80.8*scale}" height="{(bottom-top)*scale}" viewBox="-.4 {top} 80.8 {bottom-top}">')
    rect(0,0,80,163.765,board,2,'#172f27',.35)
    for r,a in data.items():
        if a['side']!='rear':continue
        xx,yy=a['xy']
        if yy<top-17 or yy>bottom+17:continue
        if r.startswith(('J','LED','LS','SW','MK')):continue
        for p in a['pads']:
            if p['drill'] or not p['n']:continue
            px,py=p['xy'];w,h=p['size']
            color='#bda17a' if not r.startswith('TP') else '#d6bd76'
            v.append(f'<g transform="rotate({p["angle"]} {px} {py})">')
            rect(px-w/2,py-h/2,w,h,color,.08)
            v.append('</g>')
        if r.startswith('TP'):continue
        # The dark package body sits inside its exported placement courtyard.
        pp=[(xx+.70*(px-xx),yy+.70*(py-yy)) for px,py in a['polygon']]
        col='#172b26' if r.startswith(('U','Q','D','R')) else '#b99a71' if r.startswith('C') else '#85948b'
        poly(pp,col,'#20372e',.07)
    for r,a in data.items():
        if a['side']!='rear':continue
        xx,yy=a['xy']
        if r.startswith('LED'):
            rect(xx-2.5,yy-2.5,5,5,'#e1e1cd',.32,'#112a22',.15);dot(xx,yy,1.6,'#b8c1a4','#86967c',.17)
        if r.startswith('MK'):
            rect(xx-1.1,yy-1.6,2.2,3.2,'#b6baaa',.26);dot(xx,yy-.42,.34,'#293a31')
    for r in ['LS1','LS2']:
        xx,yy=data[r]['xy'];rect(xx-8.75,yy-6.1,17.5,12.2,'#c0c9bb',1.2,'#172b21',.2)
        rect(xx-7.55,yy-4.9,15.1,9.8,'#73837b',1)
        for i in range(8):
            segment(xx-6.3+i*1.8,yy-3.65,xx-6.3+i*1.8,yy+3.65,'#4d6158',.32)
    jx,jy=data['J4']['xy']
    rect(jx-12,jy-11,24,32,'#403f3b',.6,'#182921',.23)
    segment(jx-10,jy-8.7,jx+10,jy-8.7,'#c5b998',.24)
    txt(jx,jy-4.3,'SD',2.5,'#eee6d3',700,'middle')
    poly([(jx-13.15,jy),(jx+13.3,jy),(jx+13.3,jy+25),(jx-10.95,jy+25),(jx-10.95,jy+20),(jx-13.15,jy+17.7)],'#c6cebf','#182b22',.22)
    rect(jx-6.7,jy+4.2,13.4,1.1,'#839187',.4)
    for p in data['J4']['pads']:
        if p['n'].isdigit():
            px,py=p['xy'];rect(px-.32,py-.5,.64,1,'#d6bb80',.05)
    txt(jx,jy+16.5,'SD-102',2.05,'#506151',600,'middle')
    if data is new:
        rect(36.5,11,14.5,4,'#11251c',.8,'#6e8774',.16)
        rect(37,13,6,24,'#af784a',.2)
    else:
        rect(7.25,33,3.5,14,'#16271d',1)
        rect(9,37.5,27,5,'#af784a',.2)
    rect(35.7,35.7,8.6,8.6,'#192923',.7,'#bb945d',.27)
    dot(40,40,3.23,'#101c19','#839a8a',.3);dot(40,40,1.7,'#2d4650');dot(39.5,39.5,.55,'#839ba2')
    xx,yy=data['J5']['xy'];rect(xx-19.4,yy-4.42,20.9,8.84,'#58655e',.55,'#172d24',.26)
    rect(xx-.2,yy-3.23,1.7,6.46,'#1d3027',.2);txt(xx-9,yy+.65,'AUDIO',1.75,'#e0e6da',700,'middle')
    xx,yy=data['SW21']['xy']
    if data is new:
        rect(xx-4.5,yy-1.8,9,3.6,'#b5beb2',.3,'#25392d',.18);rect(xx-1.9,yy-3.8,3.8,2.1,'#374d43',.20,'#182820',.17)
        for ii in [-1,0,1]:segment(xx+ii,yy-3.55,xx+ii,yy-2.23,'#78887c',.14)
    else:
        rect(xx-1.8,yy-4.5,3.6,9,'#b5beb2',.3);rect(xx+1.8,yy-1.8,2.,3.6,'#384a3b',.18)
    for r in ['J801','J802']:
        xx,yy=data[r]['xy'];rect(xx-2.7,yy-6.3,5.4,12.6,'#d6c39d',.4,'#302e24',.22)
        for k in range(10):segment(xx-1.6,yy-4.5+k,xx+1.6,yy-4.5+k,'#9e855d',.25)
    rect(8.3,45.765,63.4,98,'#bbcbc0',4,'#d7e0d2',.28)
    for yy in (50.56,138.96):rect(37,yy-1.48,6,2.96,'#93a79a',1.48)
    if top<90<bottom:
        txt(40,94,'Battery pack',3,'#52705b',600,'middle')
    xx,yy=data['J1']['xy'];rect(xx-4.8,yy-4.1,9.6,7.8,'#bfc6bc',.7,'#172e25',.22)
    rect(xx-3.55,162,7.1,1.22,'#233c31',.5)
    v.append('</svg>')
v.append('<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="932" viewBox="0 0 1480 932"><title>Rear placement of the four-inch LAB Pocket with top-edge power switch</title>')
rect(0,0,1480,932,paper)
txt(52,63,'LAB Pocket',39,ink,700);txt(319,63,'Top-edge controls',37,ink,400)
txt(1428,58,'4-INCH   /   PLACEMENT R2',15,teal,700,'end');segment(52,88,1428,88,line,1.3)
txt(52,132,'Rear assembly',23,ink,700)
window(new,78,146,4.12,-10,164.4)
txt(540,132,'Top edge',23,ink,700);txt(1428,131,'Rear view',15,muted,400,'end')
window(new,550,156,6.1,-9.5,45.3)
ox,oy=552.44,156+9.5*6.1
for x,y,X,Y,label in [(22,-4,1148,166,'Full-size SD cartridge'),(65,-1,1148,203,'Top-facing power slider'),(77,11.4,1148,266,'Right-facing audio jack'),(40,21,1148,341,'Vertical camera ribbon'),(59,37.3,1148,415,'Mirrored speakers')]:
    call(ox+x*6.1,oy+y*6.1,X,Y,label)
txt(550,523,'Power housing ends 10.5 mm from the right corner.',16,muted)
segment(540,555,1428,555,line,1.2);txt(540,602,'Dock end',23,ink,700)
txt(550,648,'Previous',17,muted,600);txt(1008,648,'Revised',17,teal,700)
window(old,550,661,4.87,141,164.35);window(new,1008,661,4.87,141,164.35)
txt(550,811,'Same 16 support parts spanned 50.1 mm.',15,muted)
txt(1008,811,'Now grouped within 20.7 mm of width.',15,muted)
txt(550,851,'USB protection stays by the port. The radio antenna stays at the lower right.',17,ink)
segment(52,882,1428,882,line,1.3)
txt(52,914,'80 × 163.765 mm PCB',15,muted);txt(1428,914,'Unrouted placement study',15,teal,600,'end')
v.append('</svg>')
outfile=out/'review/LAB-40-top-switch-layout-r2.svg';outfile.write_text('\n'.join(v))
svg=c.CDLL('librsvg-2.so.2');cairo=c.CDLL('libcairo.so.2')
def func(lib,name,restype,*types):
    f=getattr(lib,name);f.restype=restype;f.argtypes=types;return f
P,I,S=c.c_void_p,c.c_int,c.c_char_p
surface=func(cairo,'cairo_image_surface_create',P,I,I,I)(0,1480,932)
ctx=func(cairo,'cairo_create',P,P)(surface)
img=func(svg,'rsvg_handle_new_from_file',P,S,P)(bytes(outfile),None)
assert img and func(svg,'rsvg_handle_render_cairo',I,P,P)(img,ctx)
assert func(cairo,'cairo_surface_write_to_png',I,P,S)(surface,bytes(outfile.with_suffix('.png')))==0
