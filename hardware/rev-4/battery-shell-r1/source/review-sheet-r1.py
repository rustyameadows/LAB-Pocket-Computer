"""Put the installed views alongside each other at identical scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parents[1]/'review'
fonts=Path('/usr/share/fonts/truetype/dejavu')
bold=ImageFont.truetype(str(fonts/'DejaVuSans-Bold.ttf'),27)
plain=ImageFont.truetype(str(fonts/'DejaVuSans.ttf'),19)
def sheet(name,columns,w,h):
    margin=14
    im=Image.new('RGB',(margin+(w+margin)*len(columns),h+91),(246,246,242))
    d=ImageDraw.Draw(im)
    for i,(file,title,sub) in enumerate(columns):
        view=Image.open(root/f'LAB-40-{file}-r1.jpg')
        view.thumbnail((w,h),Image.Resampling.LANCZOS)
        x=margin+i*(w+margin)
        im.paste(view,(x+(w-view.width)//2,margin+(h-view.height)//2))
        d.text((x,margin+h+7),title,font=bold,fill=(25,31,30))
        d.text((x,margin+h+43),sub,font=plain,fill=(58,65,62))
    im.save(root/f'LAB-40-{name}-r1.jpg',quality=94,subsampling=0)
sheet('shell-comparison',[
    ('Jauch-covered','Cover installed','Two flush screws · 11.3 mm from PCB'),
    ('Jauch-open','Jauch · cover off','4,820 mAh · adapted power leads'),
    ('Adafruit328-open','Adafruit · cover off','2,500 mAh · factory power plug')],418,640)
sheet('socket-and-service',[
    ('cover-lifted','Cover lifts straight off','The pouch and its wiring stay on the PCB.'),
    ('PH-connected','Power socket at the lower edge','Red and black carry power. The fine leads sense temperature.')],675,450)
