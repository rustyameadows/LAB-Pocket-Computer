"""Reproduce the grayscale optical target used only in the desktop playground."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
W,H=640,350
S=3
image=Image.new("L",(W*S,H*S),227)
pen=ImageDraw.Draw(image)

def box(x,y,w,h,level):
    pen.rectangle((x*S,y*S,(x+w)*S-1,(y+h)*S-1), fill=level)

def label(x,y,text,level=25):
    pen.text((x*S,y*S),text,font=font,fill=level,anchor="lt")

font=ImageFont.truetype("DejaVuSansMono.ttf",12*S)
box(15,15,610,320,36)
box(17,17,606,316,228)
# A Siemens star reveals aliasing and focus errors near its center.
circle=(36*S,41*S,304*S,309*S)
pen.ellipse(circle,fill=242)
for sector in range(36):
    pen.pieslice(circle,sector*10,sector*10+5,fill=24)
pen.ellipse((167*S,172*S,173*S,178*S),fill=128)
# The top half provides increasingly fine periodic details in both orientations.
for i,pitch in enumerate((12,8,6,4,3,2)):
    x=325+i*47
    box(x,68,39,58,241)
    box(x,131,39,58,241)
    for bar in range(0,39,pitch):
        box(x+bar,68,min(max(1,pitch//2),39-bar),58,28)
    for bar in range(0,58,pitch):
        box(x,131+bar,39,min(max(1,pitch//2),58-bar),28)
label(325,46,"Line pairs")
label(325,211,"Gray steps")
for i,level in enumerate((0,32,64,96,128,160,192,224,255)):
    box(325+i*31,232,31,34,level)
label(325,275,"0")
label(447,275,"128")
label(582,275,"255")
box(325,300,279,1,58)
image.resize((W,H),Image.Resampling.LANCZOS).save(ROOT/"assets"/"optics-target-r1.pgm")
