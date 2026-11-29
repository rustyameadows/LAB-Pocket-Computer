"""Make the review image from the two studio renders and animate the firmware's actual frame data."""
import sys,runpy
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
root=Path(__file__).resolve().parents[1];scratch=Path(sys.argv[1]);dest=root/'review'
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
out=Image.new('RGB',(1360,1240),'#e4e5e2')
for col,side in enumerate(('front','rear')):
 img=Image.open(scratch/(side+'-studio-r2.png')).convert('RGB')
 out.paste(img,(680*col,0))
 draw=ImageDraw.Draw(out)
 draw.text((340+680*col,1200),side.capitalize(),anchor='mm',font=ImageFont.truetype(bold,28),fill='#252c2a')
out.save(dest/'LAB-Key-Deck-front-rear-r2.jpg',quality=93,optimize=True)
fw=runpy.run_path(str(root/'firmware/deck.py'))
f=ImageFont.truetype(bold,16);small=ImageFont.truetype(regular,12)
def point(side,x,y):
    return (162+326*side+int(((x-101) if side==0 else (101-x))*3.5),int(60+(y-28.235)*3.5))
base=Image.new('RGB',(650,679),'#171d21');draw=ImageDraw.Draw(base)
for side,title in enumerate(('Front','Rear')):
 cx=162+326*side
 draw.text((cx,27),title,anchor='mm',font=f,fill='#dfe5e5')
 draw.rounded_rectangle((cx-140,60,cx+140,634),8,fill='#262c30',outline='#657175',width=2)
 if side==0:
  p1=point(0,65.035,32.27);p2=point(0,136.965,104.2);draw.rectangle((*p1,*p2),outline='#535d60')
  for j in (87.5,114.5):
   x,y=point(0,j,187);draw.rounded_rectangle((x-10,y-7,x+10,y+7),2,fill='#90773e')
 else:
  x,y=point(1,101,188.325);draw.rounded_rectangle((x-15,y-8,x+15,y+8),3,outline='#8e999c',width=2)
xy={}
for key in range(1,21):
 r,c=divmod(key-1,5);x,y=point(0,74+c*13.5,125.4+r*17)
 draw.rounded_rectangle((x-10,y-10,x+10,y+10),2,fill='#394247',outline='#738085')
 draw.ellipse((x-6,y-6,x+6,y+6),fill='#20262a')
 draw.text((x,y+17),str(key).zfill(2),anchor='mm',font=small,fill='#a8b1b1')
 xy[fw['CHAIN'].index(key)]=point(0,74+c*13.5,121.23+r*17)
for i,(x,y) in enumerate(((64.5,175.5),(64.5,100.5),(64.5,50.5),(137.5,50.5),(137.5,100.5),(137.5,175.5)),20):xy[i]=point(1,x,y)
for x,y in xy.values():draw.ellipse((x-2,y-2,x+2,y+2),fill='#637174')
draw.text((325,657),'Firmware preview   /   Bottom-to-top dock wave',anchor='mm',font=f,fill='#dfe5e5')
frames=[]
for i in range(50):
 t=i/19;data=fw['render'](t,[-10.]*20,t,True);im=base.copy();glow=Image.new('RGB',im.size);g=ImageDraw.Draw(glow);dr=ImageDraw.Draw(im)
 for n,(x,y) in xy.items():
  gr,r,b=data[3*n:3*n+3];color=tuple(round(255*min(1,v/65)**.45) for v in (r,gr,b))
  if any(color):
   radius=3 if n<20 else 5;g.ellipse((x-9,y-9,x+9,y+9),fill=color)
   dr.ellipse((x-radius,y-radius,x+radius,y+radius),fill=color)
 from PIL import ImageChops
 im=ImageChops.add(im,glow.filter(ImageFilter.GaussianBlur(6)),scale=1,offset=0)
 frames.append(im)
frames[0].save(dest/'LAB-Key-Deck-dock-wave-r2.gif',save_all=True,append_images=frames[1:],duration=55,loop=0,optimize=True)
