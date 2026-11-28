from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json
root=Path(__file__).resolve().parents[1];r=root/'review'
fontdir=Path('/usr/share/fonts/truetype/dejavu')
def font(n,bold=False):return ImageFont.truetype(str(fontdir/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),n)
def page(w,h):return Image.new('RGB',(w,h),'#f5f4ee')
def txt(im,xy,t,n,b=False):ImageDraw.Draw(im).text(xy,t,font=font(n,b),fill='#172620',stroke_width=0)
def photo(im,box,k,contain=False):
    p=Image.open(r/k);x,y,w,h=box
    q=ImageOps.contain(p,(w,h)) if contain else ImageOps.fit(p,(w,h))
    im.paste(q,(x+(w-q.width)//2,y+(h-q.height)//2))
def name(shot,k='jauch',sz='40'):return f'LAB-{sz}-{k}-{shot}-system-v2.jpg'
im=page(1440,1030);txt(im,(32,22),'LAB Pocket   /   Battery pack V2',39,True)
txt(im,(34,79),'4-inch Pocket with Jauch 246524',23)
# Fit, keeping camera and USB on the overview; two independently fixed groups.
photo(im,(32,150,555,810),name('mounted'),True)
coords=json.loads((root/'validation/landmarks-40-jauch-system-v2.json').read_text())['mounted']
fit=min(555/720,810/1050);ox=32+(555-round(720*fit))//2;oy=150+(810-round(1050*fit))//2
draw=ImageDraw.Draw(im)
for key in ['mount-top','mount-bottom','lid-a','lid-b']:
    xx,yy=coords[key];x=ox+xx*fit;y=oy+yy*fit
    color='#a43d18' if key.startswith('mount') else '#165481'
    draw.ellipse((x-12,y-12,x+12,y+12),outline='white',width=5)
    draw.ellipse((x-12,y-12,x+12,y+12),outline=color,width=3)
txt(im,(46,967),'Rear · mounted',23,True)
photo(im,(615,145,392,392),name('open'))
photo(im,(1019,145,389,392),name('wiring'))
txt(im,(615,545),'Inside the pack',23,True);txt(im,(1019,545),'Internal wire terminations',22,True)
photo(im,(615,620,392,228),name('pcb'))
photo(im,(1019,620,389,228),name('underside'))
txt(im,(615,860),'Mainboard springs',23,True);txt(im,(1019,860),'Pack underside',23,True)
draw.ellipse((615,929,633,947),outline='#a43d18',width=3);txt(im,(647,923),'Two end screws mount the closed pack.',23)
draw.ellipse((615,966,633,984),outline='#165481',width=3);txt(im,(647,960),'Two diagonal screws close the lid.',23)
im.save(r/'LAB-Pocket-battery-system-overview-v2.jpg',quality=95)
im=page(1420,960);txt(im,(30,20),'How the pack connects',39,True)
txt(im,(31,80),'Four surface contacts at the USB end of the battery pack',22)
for i,(shot,title,cap) in enumerate([('pcb','Pocket PCB','S7121-42R springs, unloaded'),('underside','Pack underside','Four recessed hard-gold pads')]):
    x=30+i*692;photo(im,(x,134,668,332),name(shot))
    txt(im,(x,480),title,26,True);txt(im,(x,523),cap,21)
photo(im,(30,592,840,316),name('seated-section'))
txt(im,(897,618),'Screwed down',26,True)
for i,line in enumerate(['The green terminal board is inside','the pack. Its underside pads touch','the four springs on the Pocket.','','1.70 mm free spring height','1.50 mm nominal installed height']):
    txt(im,(897,682+30*i),line,19)
im.save(r/'LAB-Pocket-mating-contacts-v2.jpg',quality=95)
im=page(1480,776);txt(im,(30,18),'One mounting footprint, three cells',37,True)
txt(im,(32,76),'Lids removed on the 4-inch Pocket. Dimensions below run from mainboard to closed lid.',21)
for i,(k,title,cap) in enumerate([('jauch','Jauch 246524','4820 mAh  ·  14.75 mm'),('adafruit','Adafruit #328','2500 mAh  ·  15.50 mm'),('slim','Adafruit #258','1200 mAh  ·  12.55 mm')]):
    x=30+i*484;photo(im,(x,126,452,524),name('open',k),True);txt(im,(x,670),title,25,True);txt(im,(x,714),cap,22)
im.save(r/'LAB-Pocket-three-open-packs-v2.jpg',quality=94)
