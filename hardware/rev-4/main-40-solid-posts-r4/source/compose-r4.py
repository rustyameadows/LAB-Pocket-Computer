from pathlib import Path
import json,sys
from PIL import Image, ImageDraw, ImageFont
work,out=map(Path,sys.argv[1:])
image=Image.new("RGB",(1416,950),"#ebece6")
draw=ImageDraw.Draw(image)
def font(sz,bold=False):return ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-"+("Bold" if bold else "Regular")+".ttf",sz)
def label(x,y,text,sz,bold=False):
    draw.text((x,y),text,font=font(sz,bold),fill="#18302d")
def paste(name,area,center=False):
    item=Image.open(work/(name+".png")).convert("RGBA")
    if center:item=item.crop(item.getbbox())
    x,y,w,h=area
    item.thumbnail((w,h),Image.Resampling.LANCZOS)
    image.paste(item,(x+(w-item.width)//2,y+(h-item.height)//2),item)
label(45,26,"LAB Pocket   /   4-inch main board",24)
label(43,64,"R4   Closed-bottom mounts",48,True)
draw.line((44,139,1372,139),fill="#9fae9e",width=2)
for name,x,title in (("front-full",44,"Front  ·  display removed"),("rear-full",423,"Rear  ·  pack removed")):
    label(x,161,title,23,True)
    paste(name,(x,204,337,685),True)
x=830
label(x,161,"Upper battery mount",23,True)
paste("rear-camera",(x,209,541,280))
label(x,497,"The rear post sits directly below the camera.",19)
label(x,564,"Lower battery mount, viewed from the front",23,True)
paste("front-keys",(x,605,541,270))
label(x,883,"The keypad face is solid between keys 13 and 18.",19)
image.save(out/"LAB-40-solid-posts-board-r4.jpg",quality=94,subsampling=0)
