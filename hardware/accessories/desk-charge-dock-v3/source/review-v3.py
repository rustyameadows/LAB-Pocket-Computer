"""Compare identical V1/V3 camera views at the two areas marked on the V1 fit sheet."""
from pathlib import Path
from PIL import Image, ImageOps, ImageFont, ImageDraw
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

root=Path(__file__).resolve().parents[1]
out=root/'review'
fonts=Path('/usr/share/fonts/truetype/dejavu')
reg=fonts/'DejaVuSans.ttf';bold=fonts/'DejaVuSans-Bold.ttf'
def pic(v,kind):
    return root.parent/f'desk-charge-dock-v{v}/review'/f'LAB-40-dock-{kind}-v{v}.jpg'
board=Image.new('RGB',(1160,795),'#faf9f6')
d=ImageDraw.Draw(board)
for col,v in enumerate([1,3]):
    x=16+col*573
    d.text((x+3,11),f'V{v}   '+('Original' if v==1 else 'Low rear support'),font=ImageFont.truetype(str(bold),27),fill='#213135')
    for name,top,crop in [('empty',57,None),('rear',431,(162,525,768,910))]:
        im=Image.open(pic(v,name))
        if crop:im=im.crop(crop)
        im=ImageOps.fit(im,(555,354),method=Image.Resampling.LANCZOS)
        board.paste(im,(x,top))
compare=out/'LAB-40-dock-low-support-comparison-v3.jpg'
board.save(compare,quality=94)

pdfmetrics.registerFont(TTFont('Body',str(reg)));pdfmetrics.registerFont(TTFont('Title',str(bold)))
c=Canvas(str(out/'LAB-40-desk-charge-dock-fit-v3.pdf'),pagesize=(792,612),pageCompression=1)
c.setTitle('4-inch Pocket desk dock V3 | Low rear support')
def text(x,y,s,sz=10,font='Body',color='#22343a'):
    c.setFont(font,sz);c.setFillColor(HexColor(color));c.drawString(x,y,s)
def image(path,x,y,w,h):
    with Image.open(path) as im:scale=min(w/im.width,h/im.height);iw,ih=im.width*scale,im.height*scale
    c.drawImage(str(path),x+(w-iw)/2,y+(h-ih)/2,iw,ih)
text(29,570,'A low rear support for the 4-inch Pocket',24,'Title')
text(30,547,'Matched camera angles show the small change at the bottom edge of the board.',11)
image(compare,23,100,746,427)
text(29,75,'7.8 mm above the PCB bottom',13,'Title')
text(29,53,'The low rail joins both ends and bears on clear areas of the PCB. Its top sits 12.2 mm below the battery shell.',10)
text(29,25,'Desk charging dock V3     •     Fit study     •     1 / 2',8)
c.showPage()
text(29,570,'Charging pads under keys 17 and 19',24,'Title')
text(30,548,'The pads share a baseline and match the outer edges of the two switch land patterns.',11)
image(pic(3,'lands'),30,210,471,300)
text(523,475,'Both pads',13,'Title')
for i,s in enumerate(['5.90 × 4.50 mm','0.25 mm corner radius','27.00 mm center to center','5.00 mm above bottom, to center']):
    text(523,451-i*19,s,10)
text(523,350,'Viewing the keypad',12,'Title')
text(523,328,'Left is ground. Right is +5 V.',10)
text(523,307,'The dock ground spring sits',10)
text(523,291,'0.60 mm higher to lead on insertion.',10)
text(30,174,'Fit checked in CAD',12,'Title')
text(30,152,'A 22 mm slide cleared the bare PCB, nearby rear part envelopes, both loaded SD sockets and the native USB-C.',10)
text(30,135,'The two current covers and an 18 mm-deep pack envelope cleared. The base and side guides use V1 geometry.',10)
text(30,98,'Electrical integration',12,'Title')
text(30,76,'These are proposed lands. The locked PCB still needs the pad routing and isolated charger input before it can charge.',10)
text(30,59,'Check support, spring compression, pad wear and electrical sequencing on hardware.',10)
text(29,25,'Desk charging dock V3     •     Fit study     •     2 / 2',8)
c.save()
