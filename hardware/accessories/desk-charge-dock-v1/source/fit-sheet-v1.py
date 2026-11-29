"""Render the two-page US Letter studio and interface review using the native CAD views."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parents[1] / 'review'
fonts = Path('/usr/share/fonts/truetype/dejavu')
for key, name in [('Reg','DejaVuSans.ttf'), ('Bold','DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(key, str(fonts/name)))
def view(name):
    return out / f'LAB-40-dock-{name}-v1.jpg'

# A single comparison for chat, with a full-device view and a large view of the springs.
combo = Image.new('RGB', (1480, 850), '#f7f7f3')
draw = ImageDraw.Draw(combo)
display_font = ImageFont.truetype(str(fonts/'DejaVuSans-Bold.ttf'), 28)
for name, x, box, label in [('installed',18,(710,740),'Pocket seated'),('empty',747,(715,740),'Rear USB-C and spring contacts')]:
    im = Image.open(view(name))
    im.thumbnail(box,Image.Resampling.LANCZOS)
    combo.paste(im,(x+(box[0]-im.width)//2,28+(740-im.height)//2))
    draw.text((x+17,790),label,font=display_font,fill='#27383d')
combo.save(view('overview'),quality=93)

c=canvas.Canvas(str(out/'LAB-40-desk-charge-dock-fit-v1.pdf'),pagesize=(792,612),pageCompression=1)
c.setTitle('LAB Pocket 4-inch desk charging dock | V1 fit review')
ink='#203136'; muted='#4a6268'; rule='#b8c7c7'; accent='#276b65'; pale='#e4eeeb'; gold='#d3a043'
def txt(x,y,t,size=10,f='Reg',color=ink,align='left'):
    c.setFont(f,size);c.setFillColor(HexColor(color))
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x,y,t)
def line(x,y,x1,y1,color=rule,width=.7):
    c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.line(x,y,x1,y1)
def rect(x,y,w,h,fill,stroke=None,r=0):
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke or fill));c.setLineWidth(.8)
    c.roundRect(x,y,w,h,r,fill=1,stroke=int(bool(stroke)))
def photo(name,x,y,w,h):
    img=Image.open(view(name)); sf=min(w/img.width,h/img.height)
    a,b=img.width*sf,img.height*sf
    c.drawImage(str(view(name)),x+(w-a)/2,y+(h-b)/2,a,b,mask='auto')
def base(page,title,subtitle):
    txt(34,581,'LAB POCKET   /   4-INCH HARDWARE',9,'Bold',accent)
    txt(758,581,'DESK DOCK  V1',9,'Bold',accent,'right')
    txt(34,541,title,29,'Bold')
    txt(35,519,subtitle,11,color=muted)
    line(34,32,758,32);txt(34,16,'Mechanical fit study   •   Dimensions in mm',8,color=muted)
    txt(758,16,f'{page} / 2',8,'Bold',muted,'right')
def textlines(x,y,rows,size=10,step=15):
    for n,t in enumerate(rows):txt(x,y-step*n,t,size)
base(1,'Desk charging dock','The rear cable stays on the desk. Lower the Pocket into the slot to charge through its front pads.')
photo('installed',34,85,287,416)
txt(34,68,'Device seated',12,'Bold')
photo('rear',333,273,182,224)
photo('empty',525,299,232,173)
txt(333,265,'Rear, with Jauch cover',10,'Bold')
txt(525,265,'Empty dock, from the rear',10,'Bold')
line(333,247,757,247)
txt(333,222,'The bare board sets the fit',15,'Bold')
textlines(333,200,['Two stops carry the bottom PCB edge. Side guides locate the board,',
                      'and two springs press it against narrow rear ribs. The middle stays',
                      'open for both SD cards and the Pocket’s USB-C receptacle.'],10,16)
textlines(333,138,['Both smooth covers clear the dock. Their lower edge sits 20 mm',
                      'above the board bottom. A deeper, 18 mm pack envelope on the',
                      'same footprint also cleared the simulated insertion.'],10,16)
txt(333,64,'94 × 72 mm base     /     12° rearward lean',12,'Bold',accent)
c.showPage()
base(2,'Where the contacts land','Front view, looking at the keypad. Proposed host lands are gold. The dashed region marks the RF keepout.')
x=48; s=4.4; y=353
rect(x,y,80*s,21*s,'#e7ecea',rule,5)
# Ground first: its target starts closer to the edge.
for u,lo in [(16,1.75),(64,2.75)]:
    rect(x+(u-2)*s,y+lo*s,4*s,(7.25-lo)*s,gold,'#856625',1)
c.setDash(3,2);c.setStrokeColor(HexColor('#48615e'));c.rect(x+.5,y+.5,7.05*s,7.05*s,fill=0);c.setDash()
txt(x+7, y+45,'2.4 GHz',8,'Bold',accent)
txt(x+7, y+35,'keepout',8,'Reg',accent)
for u,label in [(16,'GND'),(64,'+5 V')]:
    txt(x+u*s,y+51,label,11,'Bold',ink,'center');line(x+u*s,y+47,x+u*s,y+34,'#856625')
txt(x+40*s,y+74,'Bottom of the front face',10,color=muted,align='center')
for a,b,t in [(0,16,'16'),(16,64,'48'),(64,80,'16')]:
    ya=y-14; left=x+a*s; right=x+b*s
    line(left,ya,right,ya,muted);line(left,ya-3,left,ya+3,muted);line(right,ya-3,right,ya+3,muted)
    txt((left+right)/2,ya-13,t,9,'Bold',muted,'center')
photo('lands',426,310,330,192)
txt(425,300,'Lifted 21 mm to reveal the proposed lands',9,'Bold')
txt(46,293,'Ground starts 1 mm closer to the bottom edge.',10,'Bold')
txt(46,277,'The left pad clears the antenna keepout by 6.95 mm.',10)
line(34,255,758,255)
txt(34,230,'How the base powers the Pocket',15,'Bold')
def module(x,w,a,b):
    rect(x,157,w,48,pale,None,5)
    txt(x+w/2,184,a,10,'Bold',ink,'center');txt(x+w/2,168,b,9,'Reg',muted,'center')
for a in [(34,142,'Rear dock USB-C','5 V wall adapter'),(199,153,'Dock protection','Qualified, limited 5 V'),(375,153,'Two contacts','Ground and +5 V'),(551,207,'Pocket charger input','Mux → BQ24074 → cell')]:module(*a)
for xx in [189,365,541]:txt(xx,175,'→',15,'Bold',accent,'center')
textlines(34,133,['Use a USB-C adapter advertising 1.5 A or 3 A at 5 V. The Pocket’s own USB-C takes priority if both cables are connected.',
                   'A power mux isolates the two inputs. The Pocket retains battery temperature monitoring and charge control.'],10,16)
txt(34,83,'Board revision required',10,'Bold',accent)
textlines(34,66,['The locked PCB has no dock pads or second power input. The right land needs CC2 and VBUS_OK_N rerouted.',
                  'Fit is checked in CAD. Contact wear, reverse insertion, backfeed, stability and docked RF still need bench checks.'],9,14)
c.showPage();c.save()
