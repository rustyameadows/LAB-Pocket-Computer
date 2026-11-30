"""Draw two actual transverse STL sections and the nominal desk hardware."""
from pathlib import Path
import sys
import numpy as np
import manifold3d as m
import trimesh
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1])
def mesh(name):
    s=trimesh.load_mesh(out/f"LAB-40-{name}-M2fit-r1.stl")
    return m.Manifold(m.Mesh(np.float32(s.vertices),np.uint32(s.faces)))
rear=mesh("board-rear").translate((-40,-69,-.8))
tray=mesh("pack-tray").translate((0,0,.05))
lid=mesh("Dunes-lid").translate((0,0,1.65))
scale=2
im=Image.new("RGB",(1260*scale,670*scale),"#f4f2eb")
d=ImageDraw.Draw(im)
def text(x,y,s,size,bold=False,fill='#26342f'):
    font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size*scale)
    d.text((x*scale,y*scale),s,font=font,fill=fill)
text(42,24,"How the four M2 screws hold the pack",36,True)
text(42,79,"Two sections through the assembled dummy. The board is below the tray in both views.",21)
colors=("#526761","#e4a774","#9ccab6","#444750","#d3b363")
for i,(xc,yc,title,subtitle) in enumerate(((-21,44.4,"Close the pack  ×2","Drive an 8 mm screw up from the tray underside."),(0,44.2,"Mount the pack  ×2","Drive an 8 mm screw down from the Dunes face."))):
    ox=42+i*614
    text(ox,142,title,27,True);text(ox,188,subtitle,18)
    cx=ox+276
    def pp(x,z):return ((cx+(x-xc)*22)*scale,(555-z*24)*scale)
    def section(s,color):
        paths=s.rotate((90,0,0)).slice(yc).to_polygons()
        mask=Image.new('L',im.size,0);md=ImageDraw.Draw(mask)
        paths.sort(key=lambda p:abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))),reverse=True)
        for ring in paths:
            sign=np.sum(ring[:,0]*np.roll(ring[:,1],-1)-ring[:,1]*np.roll(ring[:,0],-1))
            md.polygon([pp(x,-my) for x,my in ring],fill=255 if sign>0 else 0)
        clip=Image.new('L',im.size,0);ImageDraw.Draw(clip).rectangle((ox*scale,218*scale,(ox+555)*scale,580*scale),fill=255)
        from PIL import ImageChops
        im.paste(color,mask=ImageChops.multiply(mask,clip))
    for shape,c in zip((rear,tray,lid),colors):section(shape,c)
    rad=2.0
    if i==0:
        head=.20+2.30-rad
        outline=[(-rad,head),(rad,head),(1,head+rad-1),(1,head+8),(-1,head+8),(-1,head+rad-1)]
        low=4.12
    else:
        head=10.34-(2.30-rad)
        outline=[(-rad,head),(rad,head),(1,head-rad+1),(1,head-8),(-1,head-8),(-1,head-rad+1)]
        low=4.92-1.60
    d.polygon([pp(xc+dx,z) for dx,z in outline],fill=colors[3])
    for sign in (-1,1):
        d.polygon([pp(xc+sign*dx,z) for dx,z in ((1.01,low),(2.1,low),(2.1,low+1.60),(1.01,low+1.60))],fill=colors[4])
    for z in np.arange(head+(1.4 if i==0 else -7.8),head+(7.9 if i==0 else -1.4),.4):
        d.line([pp(xc-.96,z),pp(xc+.96,z+.13)],fill='#797b7c',width=2)
for x,color,t in ((45,colors[0],"Board"),(225,colors[1],"Tray"),(385,colors[2],"Dunes lid"),(600,colors[3],"M2 × 8 screw"),(900,colors[4],"Plain M2 nut")):
    d.rounded_rectangle((x*scale,610*scale,(x+22)*scale,632*scale),radius=4*scale,fill=color)
    text(x+32,605,t,21)
im.resize((1260,670),Image.Resampling.LANCZOS).save(out/'LAB-40-Dunes-M2-fasteners-r1.jpg',quality=94)
