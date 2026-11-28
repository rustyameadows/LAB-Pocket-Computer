"""Register art, typeset game cards, and bake sprite banks for both panels."""
from pathlib import Path
from functools import lru_cache
import json
import math
import zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'cache'
CACHE.mkdir(exist_ok=True)
R=Image.Resampling.LANCZOS
PAPER='#fff4d7'
INK='#211c18'
RED='#ab271f'
DISPLAY='/usr/share/fonts/opentype/urw-base35/URWBookman-DemiItalic.otf'
BOLD='/usr/share/fonts/truetype/lato/Lato-Bold.ttf'
SANS='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
@lru_cache(None)
def face(size,font):return ImageFont.truetype(font,size)
def text(im,xy,words,size,color=INK,font=SANS,anchor='lm'):
    ImageDraw.Draw(im).text(xy,words,fill=color,font=face(size,font),anchor=anchor)
def fit(im,w,h):
    scale=min(w/im.width,h/im.height)
    return im.resize((round(im.width*scale),round(im.height*scale)),R)
def place(im,art,x,y):
    im.paste(art,(round(x-art.width/2),round(y-art.height/2)),art)
def pill(im,words,x,y,w):
    d=ImageDraw.Draw(im);d.rounded_rectangle((x-w//2,y-24,x+w//2,y+23),radius=24,fill=INK)
    text(im,(x,y),words,21,PAPER,BOLD,'mm')
def tile_set():
    sheet=Image.open(ROOT/'art/parade-sprites-r1.png').convert('RGBA')
    w,h=sheet.size;out={}
    for i,name in enumerate(['lead0','lead1','baby','daisy']):
        x,y=i%2,i//2
        cell=sheet.crop((x*w//2,y*h//2,(x+1)*w//2,(y+1)*h//2))
        box=cell.getchannel('A').point(lambda a:255 if a>90 else 0).getbbox()
        out[name]=cell.crop(box)
    return out
def text_sprite(words,size,color=INK,font=BOLD):
    f=face(size,font);l,t,r,b=f.getbbox(words)
    im=Image.new('RGBA',(r-l+6,b-t+6))
    ImageDraw.Draw(im).text((3-l,3-t),words,font=f,fill=color)
    return im
def rosette(d,x,y,r):
    pts=[]
    for j in range(32):
        angle=j*math.pi/16
        a=r if j%2==0 else r*.76
        pts.append((round(x+math.cos(angle)*a),round(y+math.sin(angle)*a)))
    d.polygon(pts,fill=INK)
    for dx,dy in [(-4,-5),(3,2),(-5,6)]:
        d.ellipse((x+dx-1,y+dy-1,x+dx+1,y+dy+1),fill=PAPER)
def panel(base,words,small,action,art):
    card=base.copy();d=ImageDraw.Draw(card)
    d.rectangle((0,475,720,720),fill=PAPER)
    d.line((35,491,685,491),fill=RED,width=2)
    text(card,(38,515),small,17,RED,BOLD)
    text(card,(34,579),words,70,INK,DISPLAY)
    pill(card,action,360,667,640)
    return card
def art_banks():
    rules={};exec((ROOT/'src/rules.py').read_text(),rules)
    art=tile_set()
    hero=Image.open(ROOT/'art/parade-cover-r1.png').convert('RGB')
    base=Image.new('RGB',(720,720),PAPER)
    base.paste(ImageOps.fit(hero,(720,475),method=R,centering=(.53,.42)),(0,0))
    scenes={'cover':panel(base,'Polka Parade','A LADYBUG SNAKE GAME','A    Join the parade',art)}
    for key,title,kicker,action,num in [
            ('home0','All in a row.','FOUR LITTLE ONES MADE IT HOME','A    Next garden',4),
            ('home1','All in a row.','FIVE LITTLE ONES MADE IT HOME','A    Next garden',5),
            ('finish','Home together.','FIFTEEN LITTLE ONES  /  THREE GARDENS','A    Play again',6)]:
        im=Image.new('RGB',(720,720),RED)
        place(im,fit(art['daisy'],445,425),345,240)
        coords=[(110,323),(164,348),(225,363),(289,357),(347,323),(398,280)]
        for x,y in coords[:num]:place(im,fit(art['baby'],57,52),x,y)
        place(im,fit(art['lead0'],100,81),coords[num-1][0]+70,coords[num-1][1]-28)
        scenes[key]=panel(im,title,kicker,action,art)
    sprites={}
    for kind in ['lead0','lead1','baby']:
        side=57 if kind.startswith('lead') else 41
        piece=fit(art[kind],side,side)
        for direction,angle in enumerate([0,-90,180,90]):
            sprites[kind+str(direction)]=piece.rotate(angle,expand=True)
    for v in range(2):
        im=Image.new('RGBA',(63,63));d=ImageDraw.Draw(im)
        r=24+2*v
        for i in range(12):
            a=i*math.pi/6
            d.line((31+math.cos(a)*(r-2),31+math.sin(a)*(r-2),31+math.cos(a)*(r+1),31+math.sin(a)*(r+1)), fill=RED,width=2)
        place(im,fit(art['baby'],37,37),31,31-v*2)
        sprites['waiting'+str(v)]=im
        im=Image.new('RGBA',(64,64));place(im,fit(art['daisy'],57+4*v,55+4*v),32,32)
        sprites['flower'+str(v)]=im
    for n in range(7):sprites['n'+str(n)]=text_sprite(str(n),29,PAPER)
    for key,words in [('begin','Choose a direction to start'),('find','Find the baby with the red rays'),('return','Everyone’s here! Lead them to the daisy')]:
        sprites[key]=text_sprite(words,22,PAPER)
    for key,title,subtitle,action in [('line','Tangled up!','Steer clear of the little ones behind you.','A    Try again'),('edge','Over the edge!','Keep the parade on the flower bed.','A    Try again'),('burr','Prickles!','Give those black burrs a little room.','A    Try again'),('pause','Taking a breather.','The parade will wait.','A    Keep marching')]:
        card=Image.new('RGBA',(507,245));d=ImageDraw.Draw(card)
        d.rounded_rectangle((5,7,505,244),radius=24,fill=INK)
        d.rounded_rectangle((1,1,499,237),radius=24,fill=PAPER,outline=INK,width=3)
        text(card,(250,59),title,45,INK,DISPLAY,'mm');text(card,(250,117),subtitle,23,RED,SANS,'mm')
        pill(card,action,250,184,322);sprites[key]=card
    for n,name in enumerate(rules['NAMES']):
        im=Image.new('RGB',(720,720),RED);d=ImageDraw.Draw(im)
        # A broad cut-paper border frames the continuous play surface.
        for h in range(12):
            y=100+h*48
            for x in (42,678):
                d.ellipse((x-11,y-25,x+11,y+25),fill='#c74432')
                d.line((x,y-15,x,y+15),fill=RED,width=2)
        d.rounded_rectangle((68,75,652,659),radius=18,fill=INK)
        d.rounded_rectangle((72,79,648,655),radius=15,fill=PAPER)
        # The nearly full-field daisy stays light enough to read every live bug over it.
        daisy=fit(art['daisy'],551,548);alpha=np.asarray(daisy.getchannel('A'),dtype=np.float32)/255
        shade=(255-np.asarray(daisy.convert('L'),dtype=np.float32))/255
        ghost=Image.new('RGB',daisy.size,'#a88c60')
        im.paste(ghost,(360-daisy.width//2,367-daisy.height//2),Image.fromarray(np.uint8(alpha*(7+shade*31))))
        for j in range(9):
            for i in range(9):
                x,y=104+i*64,111+j*64
                d.ellipse((x-1,y-1,x+1,y+1),fill='#c4ae8b')
                if i<8 and j<8:
                    d.ellipse((x+31,y+31,x+33,y+33),fill='#ddcbb0')
        for cell in rules['BURRS'][n]:
            rosette(d,104+cell%9*64,111+cell//9*64,23)
        text(im,(37,21),'GARDEN  0%d / 03'%(n+1),15,PAPER,BOLD)
        text(im,(34,51),name,36,PAPER,DISPLAY)
        place(im,fit(art['baby'],32,29),518,40)
        text(im,(586,40),'/',23,PAPER,SANS,'mm')
        text(im,(618,40),str(len(rules['TARGETS'][n])),29,PAPER,BOLD,'mm')
        scenes['garden'+str(n)]=im
    return scenes,sprites
def run():
    scenes,sprites=art_banks();assets=scenes|sprites
    for name,im in assets.items():
        im.save(CACHE/(name+'.webp'),lossless=True,method=4)
    (CACHE/'assets.json').write_text(json.dumps(list(assets)))
    for side in (480,720):
        index={}
        with (CACHE/('atlas%d.bin'%side)).open('wb') as f:
            for name,im in assets.items():
                w=max(1,round(im.width*side/720));h=max(1,round(im.height*side/720))
                src=np.asarray(im.resize((w,h),R).convert('RGBA'),dtype=np.uint16)
                data=((src[:,:,0]>>3)<<11)|((src[:,:,1]>>2)<<5)|(src[:,:,2]>>3)
                if name in sprites:data[src[:,:,3]<124]=0x07e0
                packed=zlib.compress(data.astype('<u2').tobytes());index[name]=[f.tell(),len(packed),w,h];f.write(packed)
        (CACHE/('atlas%d.json'%side)).write_text(json.dumps(index,separators=(',',':')))
if __name__=='__main__':run()
