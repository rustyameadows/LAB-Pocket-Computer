"""Assemble the review plates from rendered objects, camera landmarks and true mesh sections."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, math
root=Path(__file__).resolve().parents[1]
review=root/'review'
paper='#f8f7f2';ink='#20302b';muted='#4f6158';green='#216d56'
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size)
def img(name,width):
    im=Image.open(review/f'LAB-40-jauch-{name}-v4.jpg')
    return im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
def label(d,p,txt,size=24,bold=False):
    d.text(p,txt,font=font(size,bold),fill=ink)
# Match the numbered leaders to projected 3D points from the exploded camera.
photo=img('exploded',1090)
sheet=Image.new('RGB',(1690,1308),paper);d=ImageDraw.Draw(sheet)
label(d,(42,30),'Inside the 4-inch Pocket battery pack',46,True)
label(d,(44,92),'Jauch 246524   /   V4',26)
sheet.paste(photo,(22,145))
coords=json.loads((root/'validation/landmarks-jauch-v4.json').read_text())['exploded']
legend=[('mounting','Mounting screws','Two M1.6 × 12 screws run through the\nclosed pack into the PCB standoffs.',-35,-22),
('lid','Rounded lid','The outward face covers the pouch.',72,-5),('nut','Captive nuts','Two M2 nuts slide into the lid bosses.',-38,1),
('cell','Protected pouch','The temperature sensor rests against\nthe cell inside the pack.',84,-18),
('terminal','Terminal board','The protected leads stay attached. Four\ngold lands face through the tray window.',-54,4),
('tray','Flat-backed tray','The pouch rests on its internal floor.\nThe outer face seats against the PCB.',70,-12),
('closure','Case screws','Two M2 × 8 screws enter from below\nand close the tray to the lid.',-48,-3),
('springs','Board interface','Four spring contacts carry the signals.\nTwo threaded standoffs take the load.',-51,24)]
for i,(key,title,body,dx,dy) in enumerate(legend,1):
    px,py=coords[key];x=round(22+px*1090/1500);y=round(145+py*1090/1500)
    ex=x+dx;ey=y+dy
    d.line((x,y,ex,ey),fill='#edf1eb',width=5);d.line((x,y,ex,ey),fill=green,width=2)
    d.ellipse((ex-14,ey-14,ex+14,ey+14),fill=green,outline='white',width=2)
    d.text((ex,ey-1),str(i),font=font(17,True),anchor='mm',fill='white')
    y0=183+(i-1)*132
    d.text((1154,y0+2),f'{i:02d}',font=font(24,True),fill=green)
    label(d,(1206,y0),title,27,True)
    d.multiline_text((1206,y0+43),body,font=font(22),spacing=4,fill=muted)
sheet.save(review/'LAB-40-exploded-guide-v4.jpg',quality=94)
# Interface pictures show the same physical set of lands from opposite faces.
sheet=Image.new('RGB',(1540,780),paper);d=ImageDraw.Draw(sheet)
label(d,(37,26),'How the pack makes contact',44,True)
for col,(shot,title,desc,order) in enumerate([('pack-lands','Pack underside','Four recessed gold lands.','Rate  ·  Ground  ·  Temperature  ·  Positive'),
                            ('board-springs','Pocket rear','Four sprung contacts, shown unloaded.','Positive  ·  Temperature  ·  Ground  ·  Rate')]):
    x=36+col*750;label(d,(x,108),title,29,True)
    sheet.paste(img(shot,716),(x,158));label(d,(x,610),desc,24,True);label(d,(x,653),order,22)
label(d,(36,721),'The lower circular recess locates over the threaded post. The screws seat the pack and compress the springs by 0.20 mm.',23)
sheet.save(review/'LAB-40-contact-interface-v4.jpg',quality=93)
# Rasterize exact intersections of the installed scene, applying the even-odd rule
# to each solid individually so that internal holes stay open.
cuts=json.loads((root/'validation/mesh-sections-v4.json').read_text())
colors={'board':'#323936','mask':'#222924','tray':'#639181','lid':'#a8bfaa','post':'#586d7b','screw':'#92a5b1','land':'#bc8a40','spring':'#d29b32','gold':'#dcad45','terminal':'#47695b'}
def section(key,xmin,xmax,zmin,zmax,pixels):
    w=round((xmax-xmin)*pixels);h=round((zmax-zmin)*pixels)
    im=Image.new('RGB',(w,h),'#eeefe8');paint=ImageDraw.Draw(im)
    for name in ('board','mask','tray','lid','terminal','land','post','screw','spring','gold'):
        for mesh in cuts[key].get(name,[]):
            lines=[[] for _ in range(h)]
            for (a,b),(c,e) in mesh:
                if e==b:continue
                top=max(0,math.ceil((zmax-max(b,e))*pixels-.5))
                bottom=min(h,math.ceil((zmax-min(b,e))*pixels-.5))
                for row in range(top,bottom):
                    z=zmax-(row+.5)/pixels
                    lines[row].append((a+(z-b)/(e-b)*(c-a)-xmin)*pixels)
            for row,line in enumerate(lines):
                line.sort()
                for x0,x1 in zip(line[::2],line[1::2]):
                    paint.line((x0,row,x1,row),fill=colors[name],width=1)
    return im
sheet=Image.new('RGB',(1540,955),paper);d=ImageDraw.Draw(sheet)
label(d,(35,25),'Two sections through the installed pack',43,True)
label(d,(35,89),'Cuts through the Blender assembly, enlarged independently.',23)
s=section('spring',-3.7,3.7,-.8,3.1,100);sheet.paste(s,(35,190));label(d,(35,143),'Spring at its working height',27,True)
s=section('mount',-5.1,5.1,-1.0,14.1,38);sheet.paste(s,(949,190));label(d,(865,143),'Long mounting screw',27,True)
label(d,(35,611),'The gold spring touches the plated pad',25,True)
d.multiline_text((35,665),'The pad sits 1.50 mm above rear copper. The spring is\n1.70 mm high before assembly. The green shoulders are\nthe tray material around the local contact opening.',font=font(23),fill=muted,spacing=9)
d.multiline_text((866,794),'The countersunk head bears on the lid. The threaded post\nis soldered to the PCB. Nominal engagement is 1.25 mm.',font=font(22),fill=muted,spacing=8)
label(d,(35,871),'Green · enclosure and pack PCB      Gold · contact path      Blue-gray · fasteners      Charcoal · Pocket PCB',23)
sheet.save(review/'LAB-40-mated-sections-v4.jpg',quality=94)
# Same camera, sensor, lighting and crop for all three lid-off variants.
sheet=Image.new('RGB',(2358,998),paper);d=ImageDraw.Draw(sheet)
for i,(kind,caption) in enumerate((('jauch','Jauch 246524   /   4820 mAh'),('adafruit','Adafruit 328   /   2500 mAh'),('slim','Adafruit 258   /   1200 mAh'))):
    x=16+i*780
    label(d,(x,29),caption,37,True)
    with Image.open(review/f'LAB-40-{kind}-open-v4.jpg') as picture:
        assert picture.size==(770,880)
        sheet.paste(picture,(x,94))
sheet.save(review/'LAB-40-three-cells-open-v4.jpg',quality=96,subsampling=0)
