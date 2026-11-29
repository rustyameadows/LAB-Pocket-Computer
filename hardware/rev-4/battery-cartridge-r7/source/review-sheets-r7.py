"""Lay out CAD renders for review. Arguments: rendered PNG directory, output root."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
images,out=[Path(a) for a in sys.argv[1:]]
dest=out/'review';bg='#F4F3EF';ink='#142B21';sub='#40574F'
def font(sz,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
def label(canvas,x,y,text,size=25,bold=False,color=ink):
    ImageDraw.Draw(canvas).text((x,y),text,font=font(size,bold),fill=color)
def place(canvas,name,rect,crop=True):
    x,y,w,h=rect
    im=Image.open(images/(name+'.png')).convert('RGBA')
    if crop: im=im.crop(im.getbbox())
    im.thumbnail((w,h),Image.Resampling.LANCZOS)
    canvas.paste(im,(round(x+(w-im.width)/2),round(y+(h-im.height)/2)),im)
def save(canvas,fn):canvas.save(dest/fn,quality=93,optimize=True)
c=Image.new('RGB',(1620,850),bg)
label(c,50,24,'R7   /   Three loaded bases',46,True)
label(c,50,92,'The cell, harness, temperature sensor and contact board stay with the base when the shell lifts.',25)
for i,(k,name,desc) in enumerate([('jauch','Jauch 4800 mAh','Insulated leads to terminal board'),('adafruit328','Adafruit 2500 mAh','Factory JST-PH in the end bay'),('batteryspace','BatterySpace 1500 mAh','Protected pack with side-mounted plug')]):
    x=35+i*535
    place(c,k+'-open',(x+12,165,500,553))
    label(c,x+15,740,name,29,True);label(c,x+15,788,desc,22,False,sub)
save(c,'LAB-40-loaded-bases-r7.jpg')
c=Image.new('RGB',(1580,1060),bg)
label(c,50,20,'R7   /   Shell and contacts',45,True)
for i,(k,n) in enumerate([('hills','Hills'),('dunes','Dunes')]):
    x=35+i*785
    place(c,k,(x,105,728,325))
    label(c,x+15,456,n,29,True)
ImageDraw.Draw(c).line((50,516,1530,516),fill='#B7C5BC',width=2)
place(c,'lifted',(35,554,730,335))
place(c,'contacts',(829,570,670,296),False)
label(c,50,910,'Shell lifted',28,True)
label(c,50,957,'Hills above the loaded Jauch base.',23,False,sub)
label(c,825,910,'Board-facing side',28,True)
label(c,825,957,'Six recessed gold lands on the terminal PCB.',23,False,sub)
save(c,'LAB-40-shell-and-contacts-r7.jpg')
