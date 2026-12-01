"""Compose the two PCB views and loose flex assemblies as one shareable plate."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
work,destination=map(Path,sys.argv[1:])
image=Image.open(work/'table.png').convert('RGB')
canvas=Image.new('RGB',(2520,1990),'#f5f5f0')
ink=ImageDraw.Draw(canvas)
def font(px,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',px)
def title(text,xy,size,bold=False,anchor='la',color='#192e2d'):
    ink.text(xy,text,font=font(size,bold),fill=color,anchor=anchor)
title('LAB Pocket Computer',(64,30),60,True)
title('4-inch board   /   R4 electrical placement',(2456,52),35,anchor='ra')
canvas.paste(image,(0,126))
marks=json.loads((work/'anchors.json').read_text())
xs=[marks[k][0] for k in ('display','front','rear')]
cells=[
    ('Detached modules','Adafruit #5795 RGB display','Seeed OV5640 autofocus camera, flex laid flat'),
    ('Front','205 front footprint centers sit beneath the LCD.','Both processors and the two flex sockets are here.'),
    ('Rear','Battery pack lifted off.','SD socket, speakers and pack contacts exposed.')
]
for x,(h,a,b) in zip(xs,cells):
    title(h,(x,1758),38,True)
    title(a,(x,1813),27)
    title(b,(x,1852),27)
ink.line((64,1917,2456,1917),fill='#c1c9c2',width=2)
title('PCB shown  ·  20 keypad switches      /      Current physical front  ·  30 switches (6 × 5)',(64,1939),26,True)
title('Package and flex bodies shown to nominal dimensions',(2456,1941),23,anchor='ra',color='#52625e')
canvas.save(destination,quality=95,subsampling=0,optimize=True)
