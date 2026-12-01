"""Show both exported parts and a true seated section through the top latch."""
from pathlib import Path
import runpy,sys
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageEnhance
repo,out=map(Path,sys.argv[1:])
b=runpy.run_path(str(Path(__file__).with_name('build-r14.py')))
_,_,g,_=b['load_tools'](repo)
def font(px,bold=False):
    name='DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans/'+name,px) if Path('/usr/share/fonts/truetype/dejavu/DejaVuSans/'+name).exists() else ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+name,px)
paper='#f6f5ef';ink='#26342e';gray='#4d6055';green='#80a995';coral='#df9e83'
canvas=Image.new('RGB',(1320,666),paper)
draw=ImageDraw.Draw(canvas)
draw.text((26,17),'Dunes snap enclosure',font=font(34,True),fill=ink)
draw.text((28,63),'R14   /   Standard pack',font=font(18),fill=gray)
open_image=ImageEnhance.Contrast(Image.open(out/'images/open.png').convert('RGB')).enhance(1.12)
open_image=open_image.resize((860,477),Image.Resampling.LANCZOS)
canvas.paste(open_image,(24,111))
draw.text((42,604),'Inside of lid',font=font(23,True),fill=ink)
draw.text((479,604),'Base with two spring tabs',font=font(23,True),fill=ink)
# Slice at X=12. Rotating about Y maps the sectional coordinates to (-Z,Y).
section=Image.new('RGB',(387,443),paper)
def pixel(y,z):
    return (int(42+(y-43)*48),int(451-z*48))
for f,color in [('standard-snap-base-r14.stl',green),('standard-dunes-snap-lid-r14.stl',coral)]:
    part=g['load'](out/'mechanical'/f)
    mask=Image.new('1',section.size)
    for poly in part.rotate((0,-90,0)).slice(b['SNAP_X']).to_polygons():
        reg=Image.new('1',section.size)
        ImageDraw.Draw(reg).polygon([pixel(y,-nx) for nx,y in poly],fill=1)
        mask=ImageChops.logical_xor(mask,reg)
    section.paste(color,(0,0,*section.size),mask)
canvas.paste(section,(909,125))
draw.text((908,93),'Seated snap · section',font=font(20,True),fill=ink)
def leader(label,pos,y,z):
    a,c=pixel(y,z); target=(909+a,125+c)
    start=(pos[0]+1,pos[1]+26)
    draw.line((start,(target[0]-35,start[1]),target),fill=ink,width=2)
    draw.ellipse((target[0]-3,target[1]-3,target[0]+3,target[1]+3),fill=ink)
    draw.text(pos,label,font=font(18),fill=ink)
leader('Spring tab',(912,310),46.12,5.18)
leader('Lid catch',(919,200),47.5,6.79)
draw.text((907,604),'One catch per short end',font=font(20,True),fill=ink)
canvas.save(out/'review/LAB-40-Dunes-snap-assembly-r14.jpg',quality=94)
Image.open(out/'images/closed.png').convert('RGB').save(out/'review/LAB-40-Dunes-snap-closed-r14.jpg',quality=94)
