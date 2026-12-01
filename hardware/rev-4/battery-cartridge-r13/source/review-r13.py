"""Label the Blender views and draw the true section through the lower end screw (X=17)."""
import sys,runpy
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops

repo,out=map(Path,sys.argv[1:])
b=runpy.run_path(str(Path(__file__).with_name('build-r13.py')))
_,_,g=b['setup'](repo)
r=out/'review'
img=Image.open(out/'images/open.png').convert('RGB')
canvas=Image.new('RGB',(1280,800),'#f4f2ec');canvas.paste(img,(0,0))
d=ImageDraw.Draw(canvas)
def font(size,heavy=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if heavy else '')+'.ttf',size)
d.text((55,727),'Dunes lid',font=font(27,True),fill='#222e2b')
d.text((55,766),'Inside face up',font=font(20),fill='#42544d')
d.text((689,727),'Adafruit base',font=font(27,True),fill='#222e2b')
d.text((689,766),'Two nut holders and two board-mount sleeves',font=font(20),fill='#42544d')
canvas.save(r/'LAB-40-Dunes-open-r13.jpg',quality=94)
Image.open(out/'images/closed.png').convert('RGB').save(r/'LAB-40-Dunes-closed-r13.jpg',quality=94)
base=g['load'](out/'mechanical/adafruit328-contact-base-r13.stl')
lid=g['load'](out/'mechanical/standard-dunes-lid-r13.stl')
nut=b['nut_gauge'](-1)-b['side'](b['axial'](44,48,.815),-1)
screw=b['screw_gauge'](-1)
art=Image.new("RGB",(1050,690),"#faf9f5")
ink=ImageDraw.Draw(art)
# Use equal axes in this optical section. A millimetre has the same size in X and Z.
def xy(x,y):return (int(245+x*45),int(616-y*45))
def profile(solid,color):
    section=solid.rotate((0,-90,0)).slice(17.)
    mask=Image.new('1',art.size)
    for poly in section.to_polygons():
        path=[xy(y+49,-x) for x,y in poly]
        region=Image.new('1',art.size);ImageDraw.Draw(region).polygon(path,fill=1)
        mask=ImageChops.logical_xor(mask,region)
    # Crop the section just inside this lug so the leader labels have open room.
    ImageDraw.Draw(mask).rectangle((xy(7.2,0)[0],0,1050,690),fill=0)
    art.paste(color,(0,0,1050,690),mask)
profile(base,'#86b49b');profile(lid,'#dea28e');profile(nut,'#bd8a38');profile(screw,'#526670')
def label(text,point,at):
    px=xy(*point)
    right=at[0]>px[0]
    box=ink.textbbox(at,text,font=font(22))
    start=(box[0]-8 if right else box[2]+8,(box[1]+box[3])//2)
    ink.line([start,px],fill='#52635e',width=2)
    ink.ellipse([px[0]-3,px[1]-3,px[0]+3,px[1]+3],fill='#34453f')
    ink.text(at,text,font=font(22),fill='#293c33')
ink.text((39,21),'How the shell closes',font=font(32,True),fill='#25332e')
ink.text((40,71),'Standard Dunes pack  /  section through the lower end screw',font=font(20),fill='#50635b')
label('M1.6 × 4 screw',(.38,4.8),(32,329))
label('Short end wall',(.65,2.6),(32,524))
label('Top-loaded M1.6 nut',(3.02,5.98),(632,278))
label('Printed base lug',(4.8,3.4),(632,421))
label('Tray floor',(6.12,.65),(632,548))
art.save(r/'LAB-40-Dunes-closure-section-r13.png')
