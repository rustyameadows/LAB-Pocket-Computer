"""Compare orthographic elevations with matched-scale longitudinal STL sections."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import math,struct
root=Path(__file__).resolve().parents[1]
paper='#f8f7f2';ink='#21302b';muted='#57635f';cell_color='#d9ad60'
width,height=792,176
scale=width/110.0
def font(n,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',n)
def triangles(path):
    raw=path.read_bytes()
    return np.array([struct.unpack_from('<9f',raw,96+50*j) for j in range(struct.unpack_from('<I',raw,80)[0])]).reshape(-1,3,3)
def section_image(meshes):
    # Same ortho scale, aim and longitudinal direction as the Blender photograph.
    plane=-12.523
    enlargement=3
    w,h=width*enlargement,height*enlargement
    s=scale*enlargement
    im=Image.new('RGB',(w,h),'#efefea');draw=ImageDraw.Draw(im)
    for t,color in zip(meshes,('#5b8074','#a3bfad',cell_color)):
        lines=[[] for i in range(h)]
        subset=t[(t[:,:,0].min(axis=1)<plane)&(t[:,:,0].max(axis=1)>plane)]
        for tri in subset:
            pts=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                if (a[0]<plane)!=(b[0]<plane):
                    p=a+(b-a)*(plane-a[0])/(b[0]-a[0]);pts.append((w/2+s*p[1],h/2-(p[2]-7)*s))
            if len(pts)!=2:continue
            (x0,y0),(x1,y1)=pts
            if abs(y1-y0)<.00001:continue
            for row in range(max(0,math.ceil(min(y0,y1)-.5)),min(h,math.ceil(max(y0,y1)-.5))):
                lines[row].append(x0+(row+.5-y0)/(y1-y0)*(x1-x0))
        for y,xs in enumerate(lines):
            xs.sort()
            for a,b in zip(xs[::2],xs[1::2]):draw.line((a,y,b,y),fill=color)
    return im.resize((width,height),Image.Resampling.LANCZOS)
sheet=Image.new('RGB',(1780,977),paper);d=ImageDraw.Draw(sheet)
d.text((38,25),'4-inch Pocket   /   Battery pack depth',font=font(48,True),fill=ink)
d.text((40,102),'Closed pack, side elevation',font=font(29,True),fill=ink)
d.text((862,102),'Longitudinal section',font=font(29,True),fill=ink)
d.rectangle((1151,111,1172,133),fill=cell_color)
d.text((1182,105),'Maximum cell envelope',font=font(25),fill=muted)
for i,(kind,label,capacity) in enumerate([('jauch','Jauch 246524','4820 mAh'),('adafruit','Adafruit 328','2500 mAh'),('slim','Adafruit 258','1200 mAh')]):
    y=175+i*244
    meshes=[triangles(root/'mechanical'/f'{kind}-{part}-v4.stl') for part in ('tray','lid','dummy')]
    depth=meshes[1][:,:,2].max()-meshes[0][:,:,2].min()
    gauge=meshes[2][:,:,2].max()-meshes[2][:,:,2].min()
    d.text((40,y),label+'    /    '+capacity,font=font(31,True),fill=ink)
    d.text((862,y),f'{gauge:.1f} mm cell',font=font(26),fill=muted)
    yy=y+48
    with Image.open(root/'review'/f'LAB-40-{kind}-side-elevation-v4.jpg') as f:
        sheet.paste(f.resize((width,height),Image.Resampling.LANCZOS),(40,yy))
    sheet.paste(section_image(meshes),(862,yy))
    x=1659
    base=yy+height/2+(7-.05)*scale
    top=base-depth*scale
    d.line((x,top,x,base),fill=ink,width=2)
    for line in (base,top):d.line((x-7,line,x+7,line),fill=ink,width=2)
    d.text((1672,(top+base)/2-27),f'{depth:.2f}',font=font(28,True),fill=ink)
    d.text((1673,(top+base)/2+7),'mm',font=font(23),fill=muted)
d.text((40,929),'All six views use the same scale. Installed depth is measured from the rear PCB face to the outside of the lid.',font=font(24),fill=muted)
sheet.save(root/'review/LAB-40-three-pack-depths-v4.jpg',quality=96,subsampling=0)
