"""Compose two overall CAD views and the same recess before and after insertion."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
images,out=map(Path,sys.argv[1:])
paper='#F6F4EF';ink='#213A32'
sheet=Image.new('RGB',(1560,790),paper)
def label(x,y,s,sz,bold=False):
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
    ImageDraw.Draw(sheet).text((x,y),s,font=font,fill=ink)
def image(name,x,y,w,h,crop=False):
    im=Image.open(images/(name+'.png')).convert('RGBA')
    if crop:im=im.crop(im.getbbox())
    im.thumbnail((w,h),Image.Resampling.LANCZOS);sheet.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2),im)
label(44,28,'R9   /   Recessed pill inserts',42,True)
for x,name in [(30,'hills'),(406,'dunes')]:
    image(name,x,125,350,545,True);label(x+14,693,name.title(),27,True)
for y,name,title in [(108,'open','Open recess'),(431,'filled','With starter insert')]:
    label(820,y,title,25,True);image(name,814,y+44,700,245)
sheet.save(out/'review/LAB-40-pill-recess-review-r9.jpg',quality=95,optimize=True)
