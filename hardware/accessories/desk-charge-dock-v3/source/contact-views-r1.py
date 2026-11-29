"""Compose the review images. Profile lines come from actual sections of the V3 fit STL."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont,ImageOps
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union

root=Path(__file__).resolve().parents[1];out=root/'review'
build=Path(sys.argv[1]); audit=json.loads((build/'sections.json').read_text())
fp=Path('/usr/share/fonts/truetype/dejavu')
bg='#faf9f6'; dark='#213537'; secondary='#40585c'; orange='#ef5724'; blue='#0087c6'
def font(sz,bold=False):return ImageFont.truetype(str(fp/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),sz)
def put(d,x,y,text,sz=23,bold=False,fill=dark,anchor=None):
    d.text((x,y),text,font=font(sz,bold),fill=fill,anchor=anchor)
def save(img,name):
    img.save(out/f'LAB-40-dock-{name}-v3-detail-r1.png',optimize=True)
def pasted(page,name,box_px):
    x,y,w,h=box_px
    im=Image.open(build/(name+'.jpg'))
    page.paste(ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS),(x,y))
photo=Image.new('RGB',(1110,982),bg)
d=ImageDraw.Draw(photo)
put(d,32,16,'Seated Pocket',32,True)
put(d,32,59,'Part of the rear rail is cut away to expose the PCB.',23,fill=secondary)
pasted(photo,'seated-reveal',(30,103,1050,367))
put(d,32,494,'Inside the empty dock',32,True)
put(d,32,537,'Looking into the same slot from the keypad side, with the front lip cut away.',23,fill=secondary)
pasted(photo,'receiver',(30,582,1050,333))
for x,col,label in [(32,orange,'Rear rail touches bare PCB'),(584,blue,'Stops carry the PCB edge')]:
    d.rounded_rectangle((x,942,x+22,964),radius=3,fill=col)
    put(d,x+31,937,label,22,True)
save(photo,'contact-reveal')
imprint=Image.new('RGB',(1180,612),bg);d=ImageDraw.Draw(imprint)
put(d,26,17,'Contact pattern on the PCB',33,True);put(d,26,66,'Rear view with the dock hidden. Orange marks where the seated rail meets the board.',22,fill=secondary)
pasted(imprint,'board-imprint',(24,116,1132,471))
save(imprint,'board-contact-map')

def section_sheet(kinds,name):
    W=610*len(kinds); H=764
    img=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(img)
    put(d,28,19,'Side cuts through the seated dock',34,True)
    put(d,29,76,'Both cuts use the same scale. The PCB is shown upright.',23,fill=secondary)
    for i,key in enumerate(kinds):
        x=i*610
        if i:d.line([(x,133),(x,731)],fill='#c7d0cd',width=2)
        title={'edge stop':'Through a board stop','microSD':'Through a microSD socket','USB-C':'Through the Pocket USB-C'}[key]
        put(d,x+28,130,title,25,True)
        put(d,x+30,182,'Keypad side',17,fill=secondary)
        put(d,x+576,182,'Battery side',17,fill=secondary,anchor='ra')
        ox=x+266;oy=502;scale=19
        def xy(z):return (ox+z[0]*scale,oy-z[1]*scale)
        def polygon(coords,fill,outline=None,width=1):
            a=[xy(z) for z in coords];d.polygon(a,fill=fill)
            if outline:d.line(a+[a[0]],fill=outline,width=width,joint='curve')
        def seg(p,q,col,w):d.line((xy(p),xy(q)),fill=col,width=w)
        def area_polygons(shape):
            if shape.geom_type=='Polygon':yield shape
            else:
                for a in shape.geoms:
                    if a.geom_type=='Polygon':yield a
        # Clip to the same local window around the seating interface in both sections.
        cut=unary_union([Polygon(loop).buffer(0) for loop in audit['sections'][key]['loops']]).intersection(box(-9.9,-5.5,9.1,13.6))
        for p in area_polygons(cut):
            polygon(list(p.exterior.coords),'#b9c9cf','#627b85',2)
            for hole in p.interiors:polygon(list(hole.coords),bg,'#627b85',1)
        polygon([(-.8,0),(.8,0),(.8,13.5),(-.8,13.5)],'#2e5550','#21453b',2)
        put(d,ox,229,'PCB',19,True,anchor='ma')
        seg((0,13.45),(0,12.5),'#b5d9d2',1)
        if key=='edge stop':
            # Upper bearing endpoint measured at this x in the rear-plane impression.
            impression=unary_union([Polygon(loop).buffer(0) for loop in audit['rear']])
            contact=impression.intersection(LineString([(-31.5,.003),(-31.5,7.79)]))
            seg((.8,contact.bounds[1]),(.8,contact.bounds[3]),orange,7)
            seg((-.8,0),(.8,0),blue,8)
            ux,uy=xy((.8,4.25));d.line([(ux+5,uy),(ux+75,uy-35),(x+540,uy-35)],fill=orange,width=3)
            put(d,x+542,uy-56,'Rear support',17,True,anchor='ra')
            ux,uy=xy((0,0));d.line([(ux,uy+6),(ux-45,uy+42),(x+74,uy+42)],fill=blue,width=3)
            put(d,x+75,uy+47,'Bottom stop',17,True)
            lines=['The lower edge rests on a flat stop.','Behind it, the rail meets the PCB face.']
        else:
            ref='J3' if key=='microSD' else 'J1'
            f=next(a for a in json.loads((root/'validation/board-interface-v3.json').read_text())['rear'] if a['ref']==ref)
            back=.8+f['depth']; lo=f['h0']; high=min(f['h1'],12.6)
            polygon([(.8,lo),(back,lo),(back,high),(.8,high)],'#77738a','#494858',2)
            # The envelope is the conservative outer component boundary used by the fit study.
            # Read horizontal distance from the actual production STL at mid-rail height.
            at_h=3.0
            probe=cut.intersection(LineString([(back+.01,at_h),(12.5,at_h)]))
            gap=probe.bounds[0]-back
            assert abs(gap-.55)<.01
            ux,uy=xy((back+gap/2,at_h))
            d.line([(ux,uy),(ux,uy-69),(ux+45,uy-103),(x+574,uy-103)],fill=dark,width=2)
            put(d,x+574,uy-125,'0.55 mm air gap',17,True,anchor='ra')
            lines=[('The SD socket' if key=='microSD' else 'The USB-C socket')+' sits in a relief in the rail.',
                   'Purple shows its modeled outer envelope.']
        for j,t in enumerate(lines):put(d,x+30,625+j*34,t,22)
    d.line([(29,710),(W-29,710)],fill='#b9c5c2',width=2)
    for x,col,label in [(29,'#b9c9cf','Dock plastic'),(267,'#2e5550','PCB'),(405,'#77738a','Socket envelope'),(781,'#ffffff','Air')]:
        d.rectangle((x,731,x+18,749),fill=col,outline='#687c7b')
        put(d,x+27,725,label,18,fill=secondary)
    save(img,name)
section_sheet(['edge stop','microSD'],'support-sections')
section_sheet(['edge stop','USB-C'],'usb-section')
