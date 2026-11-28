"""Plot a true centre-plane cut from the sculpted accessory STL at the right top seat."""
from pathlib import Path
import sys,runpy
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
lib=runpy.run_path(str(root/'build-frames-r1.py'))
shape=lib['from_stl'](root/'cad/LAB-40-sculpted-mounted-r1.stl')
contours=shape.rotate((90,0,0)).slice(lib['Y_STATIONS'][0]).to_polygons()
out=Path(sys.argv[1])
bg='#f5f2ed';ink='#222923'
img=Image.new('RGB',(1450,760),bg); pen=ImageDraw.Draw(img)
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if b else 'Regular')+'.ttf',s)
def label(x,y,text,s,b=False):pen.text((x,y),text,font=font(s,b),fill=ink)
label(36,21,'How the frame seats',45,True)
label(38,82,'Section through the upper right magnet of the sculpted frame',23)
# Render cross-section to a clipping viewport to crop the opposite side of the ring.
view=Image.new('RGB',(793,550),bg);v=ImageDraw.Draw(view)
def xy(x,z):return (round((x-32.2)*62),round(528-z*42))
def rect(x0,z0,x1,z1,color):v.rectangle((*xy(x0,z1),*xy(x1,z0)),fill=color)
col={'frame':'#a18573','glass':'#444c51','magnet':'#43758a','steel':'#d59b50','board':'#383e35','tape':'#e8c99b'}
# Depth and lateral axes have independent drawing scales for readability.
rect(32.1,0,40,1.60,col['board']);rect(32.1,4.75,37.415,6.21,col['glass'])
rect(37.75,1.60,39.75,1.77,col['tape']);rect(37.75,1.77,39.75,2.27,col['steel'])
for loop in contours:
    points=[(float(x),float(-y)) for x,y in loop]
    if max(x for x,_ in points)<32: continue
    v.polygon([xy(x,z) for x,z in points],fill=col['frame'])
rect(39.42-1.5,2.75,39.42+1.5,4.75,col['magnet'])
img.paste(view,(28,141));pen=ImageDraw.Draw(img)
for i,(k,a,b) in enumerate([
    ('frame','Printed wave','Rigid seat carries side loads.'),
    ('magnet','Magnet in the frame','One 3 × 2 mm disc per seat.'),
    ('steel','Steel tab on the board','2 × 6 × 0.50 mm, bonded with film.'),
    ('glass','Display module','Glass edge clears the accessory.'),
    ('board','Pocket PCB','The display has its own bonded tray.')]):
    yy=166+i*92;pen.rounded_rectangle((866,yy+6,890,yy+30),radius=4,fill=col[k])
    label(910,yy,a,27,True);label(910,yy+37,b,21)
label(38,691,'The magnet sits behind 0.48 mm of plastic. Four identical seats share the attachment.',23)
img.save(out/'LAB-40-magnetic-seat-section-r1.png')
