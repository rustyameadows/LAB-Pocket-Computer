"""Compose the actual Blender views. Arguments: Blender PNG folder, R8 output."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
images,out=map(Path,sys.argv[1:])
dest=out/'review';paper='#F6F4EF';ink='#213A32'
def txt(im,pos,line,size,bold=False):
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
    ImageDraw.Draw(im).text(pos,line,font=font,fill=ink)
def place(im,name,rect,crop):
    p=Image.open(images/(name+'.png')).convert('RGBA')
    if crop:p=p.crop(p.getbbox())
    x,y,w,h=rect;p.thumbnail((w,h),Image.Resampling.LANCZOS)
    im.paste(p,(x+(w-p.width)//2,y+(h-p.height)//2),p)
sheet=Image.new('RGB',(1590,705),paper)
txt(sheet,(46,32),'R8   /   Battery pack feet',43,True)
place(sheet,'hills',(35,131,356,465),True)
place(sheet,'dunes',(400,131,356,465),True)
place(sheet,'lifted',(795,135,747,448),False)
for x,t in [(50,'Hills'),(418,'Dunes'),(804,'Insert lifted')]:txt(sheet,(x,615),t,27,True)
txt(sheet,(804,656),'Glue wells at the ends. Flush screw in the center.',20)
sheet.save(dest/'LAB-40-pill-feet-review-r8.jpg',quality=94,optimize=True)
detail=Image.new('RGB',(1480,975),paper)
txt(detail,(46,24),'R8   /   Screw pocket and desk clearance',42,True)
place(detail,'socket',(54,120,1372,457),False)
txt(detail,(54,598),'One pocket at each end, on the existing mounting screw centerline.',26)
place(detail,'profile',(60,682,1360,207),True)
txt(detail,(58,919),'Hills in profile. The two flat foot faces sit 0.69 mm above the highest point of this shell.',22)
detail.save(dest/'LAB-40-screw-pocket-profile-r8.jpg',quality=94,optimize=True)
