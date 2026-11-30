"""Compose projected Blender views and one dimensioned section; units in the section are mm."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys,json,math
work,out=[Path(x).resolve() for x in sys.argv[1:3]]
S=2
paper='#f5f5ee';ink='#172f2b';sub='#48635b';line='#c6cfc7';accent='#71ffdd';outline='#174f43'
W=1560
fontbase=Path('/usr/share/fonts/truetype/lato')
def ft(size,bold=False):return ImageFont.truetype(str(fontbase/('Lato-Bold.ttf' if bold else 'Lato-Regular.ttf')),round(size*S))
def start(height):
 global im,d
 im=Image.new('RGB',(W*S,height*S),paper);d=ImageDraw.Draw(im)
def txt(x,y,t,size,col=ink,b=False):d.text((int(x*S),int(y*S)),t,font=ft(size,b),fill=col,anchor='lt')
def ln(points,c,width):
 d.line([(round(x*S),round(y*S)) for x,y in points],fill=c,width=max(1,round(S*width)),joint='curve')
def rec(x,y,X,Y,c):d.rectangle(tuple(round(v*S) for v in (x,y,X,Y)),fill=c)
def polygon(p,c):d.polygon([(round(x*S),round(y*S)) for x,y in p],fill=c)
def image(path,x,y,w,h,bg=paper):
 orig=Image.open(path).convert('RGBA').resize((round(w*S),round(h*S)),Image.Resampling.LANCZOS)
 backing=Image.new('RGBA',orig.size,bg);backing.alpha_composite(orig)
 im.paste(backing.convert('RGB'),(round(x*S),round(y*S)))
def finish(name):
 im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS).save(out/name)
anchors=json.loads((work/'anchors.json').read_text())
start(858)
txt(36,24,'Upper battery post and camera ribbon socket',42,b=True)
txt(36,83,'Pocket 4-inch  /  Current M2 board R3',20,sub)
for idx,(key,title,cap) in enumerate([('front','Front  ·  screen removed','Dashed circle = the post hole behind the camera socket (J501).'),('rear','Rear  ·  battery pack removed','Solid circle = the upper M2 post (H901). The camera lens is above it.')]):
 x=36+idx*756;y=175;w=732;h=w*864/1024
 txt(x,128,title,26,b=True);image(work/(key+'.png'),x,y,w,h)
 pts=[(x+w*u/1024,y+h*v/864) for u,v in anchors[key]['ring']]
 spans=[pts] if key=='rear' else [pts[i:i+9] for i in range(0,120,14)]
 for color,width in [(outline,4.8),(accent,2.7)]:
  for p in spans:ln(p,color,width)
 txt(x,y+h+19,cap,20,ink)
finish('LAB-40-R3-camera-post-two-faces-r1.png')
start(602)
txt(36,27,'Where the two parts meet',39,b=True)
txt(36,88,'Front and rear board views',23,b=True);txt(590,88,'Section through the upper post',23,b=True)
for i,key in enumerate(['front-context','rear-context']):
 x=36+i*258;w=236;h=w*850/500;y=134
 image(work/(key+'.png'),x,y,w,h)
 u,v=anchors[key]['center'];cx=x+w*u/500;cy=y+h*v/850
 for r,c,wd in [(10.2,outline,4.3),(10.2,accent,2.4)]:
  d.ellipse([round((cx-r)*S),round((cy-r)*S),round((cx+r)*S),round((cy+r)*S)],outline=c,width=round(wd*S))
 txt(x+68,y+h+16,('Front','Rear')[i],19,sub)
ln([(555,94),(555,562)],line,1)
# A true-scale transverse nominal section with the front face up.
ox,oy,mm=997,363,42
def px(x):return ox+x*mm
def py(z):return oy-z*mm
def block(a,b,A,B,c):rec(px(a),py(B),px(A),py(b),c)
def prof(points,c):polygon([(px(x),py(z)) for x,z in points],c)
# Camera socket exterior envelope from the Jushuo body drawing.
block(-8.05,1.6,8.05,3.6,'#8d8774')
block(-7.99,1.62,7.99,3.56,'#d5d0bb')
txt(px(-4.38),py(2.81),'Camera ribbon socket  ·  J501',23,ink,True)
for a,A in [(-8.82,-1.50),(1.50,8.82)]:
 block(a,0,A,1.6,'#ad8f60')
 # Core plies are suggested by a single section fill. No fictitious copper layers.
 block(a,1.57,A,1.60,'#354641');block(a,0,A,.035,'#354641')
# Nominal post section: head, shoulder, pilot and through threaded bore.
for sign in (-1,1):
 prof([(sign*.82,-2.0),(sign*1.98,-2.0),(sign*2.175,-1.82),(sign*2.175,0),(sign*1.40,0),(sign*1.40,1.24),(sign*1.24,1.40),(sign*.82,1.40)],'#787f7b')
 block(*([.91,-1.88,1.94,-.08] if sign>0 else [-1.94,-1.88,-.91,-.08]),'#9ca39e')
 # section fill hatch confined to the metal body
 for i in range(4):
  x=.95+i*.22
  ln([(px(sign*x),py(-1.66)),(px(sign*(x+.27)),py(-1.39))],'#767e78',1)
 block(*([1.43,-.035,2.61,0] if sign>0 else [-2.61,-.035,-1.43,0]),'#c49a4b')
# Leaders point at the solid pilot and the tiny clearance above it.
ln([(px(1.12),py(1.49)),(px(2.55),py(1.13)),(px(4.1),py(1.13))],'#17664e',1.75)
txt(px(4.26),py(1.34),'0.20 mm nominal gap',18,ink,True)
txt(px(-8.30),py(1.07),'PCB  ·  1.60 mm',20,ink,True)
ln([(px(1.52),py(-1.1)),(px(3.35),py(-1.45)),(px(4.0),py(-1.45))],sub,1.65)
txt(px(4.14),py(-1.22),'Battery post  ·  H901',18,ink,True)
txt(594,483,'The collar enters 1.40 mm into the nominal 1.60 mm board.',23,ink,True)
txt(594,526,'At the tolerance limits, its tip could protrude 0.06 mm on the socket side.',19,sub)
txt(594,557,'Section shows nominal dimensions. Socket internals and threads are omitted.',16,sub)
finish('LAB-40-R3-camera-post-board-and-section-r1.png')
