"""Draw 1:1 horizontal-to-vertical scale CAD sections through the adhesive rail, x=17 mm."""
import sys,runpy
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
g=runpy.run_path(str(Path(__file__).with_name('geometry-r7.py')))
r6,out=map(Path,sys.argv[1:]);d=out/'mechanical'
im=Image.new('RGB',(1670,810),'#FBFBF8');ink='#193129';dr=ImageDraw.Draw(im)
def text(x,y,s,sz,bold=False):
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
    dr.text((x,y),s,font=font,fill=ink)
def cross(body,yl,color):
    # After rotating about Y, the plane z=-17 corresponds to original x=17, and X is original Z.
    polys=body.rotate((0,90,0)).slice(-17).to_polygons()
    mask=Image.new('1',im.size); pen=ImageDraw.Draw(mask)
    import numpy as np
    def area(p): return .5*sum(p[i,0]*p[(i+1)%len(p),1]-p[(i+1)%len(p),0]*p[i,1] for i in range(len(p)))
    for p in sorted(polys,key=lambda p:-abs(area(p))):
        pts=[(int(707+10.8*y),int(yl-10.8*z)) for z,y in p]
        pen.polygon(pts,fill=1 if area(p)>0 else 0)
    im.paste(color,(0,0,im.width,im.height),mask)
text(42,22,'R7   /   Where the thickness went',46,True)
text(44,86,'Longitudinal sections at the same scale. Cut 17 mm off center through one slim-pack support rail.',24)
for i,(name,note,floor,k,style) in enumerate([('Printed R6','15.41 mm','2.65 mm floor','old','hills'),('Jauch R7','13.41 mm','0.96 mm floor','jauch','hills'),('Slim R7','11.66 mm','0.96 mm skin, raised rail','batteryspace','hills')]):
    yl=335+195*i
    if k=='old':
        base=g['load'](r6/'LAB-40-Jauch-common-bottom-plate-r6.stl');shell=g['load'](r6/'LAB-40-Jauch-hills-shell-r6.stl')
        cell=g['load'](r6.parents[1]/'mechanical/jauch-dummy-v4.stl')
    else:
        base=g['load'](d/f'{k}-base-r7.stl');cell=g['cellbody'](k)
        shell=g['load'](d/f'{"standard" if k=="jauch" else "slim"}-hills-shell-r7.stl')
    cross(base,yl,'#3E6956');cross(cell,yl,'#B5BCC0');cross(shell,yl,'#86B299')
    text(1280,yl-137,name,30,True);text(1280,yl-93,note,28);text(1280,yl-52,floor,20)
text(45,755,'Dark green   Base      •      Silver   Cell envelope      •      Light green   Hills shell',21)
im.save(out/'review/LAB-40-depth-sections-r7.jpg',quality=94)
