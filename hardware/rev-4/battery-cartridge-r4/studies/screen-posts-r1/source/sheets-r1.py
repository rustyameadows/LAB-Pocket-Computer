"""Compose the two mechanical review sheets from the Blender photographs."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1])
fontdir=Path('/usr/share/fonts/truetype/lato')
def f(size):return ImageFont.truetype(str(fontdir/'Lato-Semibold.ttf'),size)
def sheet(names,labels,output,width,height):
    margin,gap=18,12
    img=Image.new('RGB',(2*margin+len(names)*width+(len(names)-1)*gap,height+72),(244,245,242))
    ink=ImageDraw.Draw(img)
    for i,(src,label) in enumerate(zip(names,labels)):
        x=margin+i*(width+gap)
        photo=Image.open(root/f'LAB-40-{src}-r1.jpg').resize((width,height),Image.Resampling.LANCZOS)
        img.paste(photo,(x,12))
        ink.text((x,height+24),label,font=f(25),fill=(32,43,45))
    img.save(root/f'LAB-40-{output}-r1.jpg',quality=94,subsampling=0)
sheet(['board-posts','tray-secured','display-installed'],
      ['Posts on the PCB','Carrier screwed down','Display bonded to the carrier'],'mount-sequence',456,480)
sheet(['mount-detail','underside-pocket'],
      ['Screw, carrier and threaded post','Locating pocket under the carrier'],'mount-closeups',570,420)
