"""Build print-quality game screens and indexed RGB565 banks from the two art atlases."""
import io, json, math, random, struct, zlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'cache'
OUT.mkdir(exist_ok=True)
R=Image.Resampling.LANCZOS
PAPER='#fff8e9'; INK='#211e19'; RED='#b92b28'; HOT='#ce352c'; LIGHT='#cec4ae'; MUTED='#695f50'
SER='/usr/share/fonts/opentype/urw-base35/URWBookman-Demi.otf'
ITAL='/usr/share/fonts/opentype/urw-base35/URWBookman-DemiItalic.otf'
SANS='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
BOLD='/usr/share/fonts/truetype/lato/Lato-Bold.ttf'

@lru_cache(None)
def font(path,size): return ImageFont.truetype(path,size)
def txt(im,at,words,size,face=SANS,color=INK,anchor='la'):
    ImageDraw.Draw(im).text(at,words,font=font(face,size),fill=color,anchor=anchor)
def caps(im,at,words,size=15,col=RED,space=2):
    x,y=at;f=font(BOLD,size);d=ImageDraw.Draw(im)
    for ch in words.upper():
        d.text((round(x),y),ch,font=f,fill=col,anchor='lt');x+=f.getlength(ch)+space
def fit(im,w,h):
    im=im.copy();im.thumbnail((w,h),R)
    return im
def place(im,obj,x,y):
    im.paste(obj,(round(x-obj.width/2),round(y-obj.height/2)),obj)
def sized(im,w,h):
    ratio=min(w/im.width,h/im.height)
    return im.resize((round(im.width*ratio),round(im.height*ratio)),R)
def sheet(path,labels):
    im=Image.open(path).convert('RGBA'); out={}
    for i,label in enumerate(labels):
        x,y=i%3,i//3
        tile=im.crop((x*im.width//3,y*im.height//2,(x+1)*im.width//3,(y+1)*im.height//2))
        a=tile.getchannel('A')
        box=a.point(lambda a:255 if a>80 else 0).getbbox()
        out[label]=tile.crop(box)
    return out
def paper():
    a=np.empty((720,720,3),dtype=np.int16)
    noise=np.random.default_rng(17).choice([-3,0,0,0,0,0,1],size=(720,720,1))
    a[:]=[255,248,233];return Image.fromarray(np.uint8(np.clip(a+noise,0,255)))
def button(im,words,y=646):
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((76,y-26,644,y+28),radius=27,fill=INK)
    txt(im,(360,y+1),words,23,BOLD,PAPER,'mm')
def image_text(words,size,face=SANS,color=INK,pad=3):
    f=font(face,size);l,t,r,b=f.getbbox(words)
    im=Image.new('RGBA',(r-l+pad*2,b-t+pad*2))
    ImageDraw.Draw(im).text((pad-l,pad-t),words,font=f,fill=color)
    return im

def prepare():
    ns={};exec((ROOT/'src/rules.py').read_text(),ns)
    gardens,names=ns['GARDENS'],ns['NAMES']
    art=sheet(ROOT/'art/courier-r1.png',['idle','crouch','rise','fly','land','proud'])
    art.update(sheet(ROOT/'art/garden-r1.png',['poppy','daisy','bud','box','home','letter']))
    trip=Image.open(ROOT/'art/concepts-r1.png').convert('RGB')
    dims={'poppy':(92,83),'daisy':(89,81),'bud':(34,42),'box':(70,87),'home':(99,96),'letter':(39,32)}
    sprites={k:sized(art[k],*v) for k,v in dims.items()}
    for k in ('idle','crouch','rise','fly','land','proud'):
        sprites[k]=sized(art[k],92,79);sprites[k+'L']=ImageOps.mirror(sprites[k])
    for i in range(10):
        sprites['n'+str(i)]=image_text(str(i),29,BOLD)
    for hint,words in {'collect':'Pick up the letters, then land at the cottage.',
                       'allmail':'Postbag full. Head for the cottage!',
                       'stuck':'Petals folded? Undo a hop to try another path.',
                       'letters':'The cottage needs every letter.',
                       'path':'Hop to an open flower along a dotted path.'}.items():
        sprites[hint]=image_text(words,20,SANS,INK)
    base=paper()
    scenes={}
    cover=base.copy()
    caps(cover,(44,29),'A ladybug puzzle',17)
    txt(cover,(39,59),'Poppy Post',90,ITAL,INK,'lt')
    # Postage stamp made from the illustrated concept. The perforations are part of the cover.
    d=ImageDraw.Draw(cover);d.rectangle((37,169,683,589),fill='#f4e1bb',outline=INK,width=2)
    picture=ImageOps.fit(trip.crop((0,0,trip.width//3-3,trip.height)),(607,382),R,centering=(.5,.57))
    cover.paste(picture,(57,188));d.rectangle((56,187,664,570),outline=INK,width=2)
    for x in range(42,684,20):
        for y in (167,591): d.ellipse((x-5,y-5,x+5,y+5),fill=PAPER)
    for y in range(174,589,20):
        for x in (36,684): d.ellipse((x-5,y-5,x+5,y+5),fill=PAPER)
    button(cover,'A   Start the post round')
    scenes['cover']=cover
    guide=base.copy();caps(guide,(44,35),'Poppy Post  /  Flight school')
    txt(guide,(42,80),'Your first delivery',55,ITAL,INK,'lt')
    rows=[('letter','Gather the mail','Hop along the dotted paths.'),
          ('poppy','Watch the petals','Red poppies fold when you leave.'),
          ('daisy','Plan a return','White daisies stay open for another hop.'),
          ('home','Deliver every letter','Land at the cottage with a full postbag.')]
    for j,(a,t,b) in enumerate(rows):
        y=195+j*102;place(guide,sized(art[a],76,70),94,y+11)
        txt(guide,(158,y-12),t,28,SER,INK,'lt');txt(guide,(159,y+26),b,21,SANS,MUTED,'lt')
    button(guide,'A   Fly the first route');scenes['guide']=guide
    for key,sub,heading,subject,action in [('delivered','Delivery receipt','Signed, sealed.','proud','A   Continue'),
                ('finished','Post round complete','Home for tea.','idle','A   Play again'),
                ('pause','Poppy Post','On a tea break.','crouch','A   Resume')]:
        card=base.copy()
        caps(card,(45,43),sub,16)
        txt(card,(41,94),heading,66,ITAL,INK,'lt')
        place(card,sized(art[subject],318,260),360,326)
        if key=='pause':
            txt(card,(360,506),'Your letters can wait.',27,SER,INK,'mm')
            txt(card,(360,568),'B   Restart this route',21,SANS,MUTED,'mm')
        elif key=='delivered':
            caps(card,(132,504),'Hops',15);caps(card,(403,504),'Shortest route',15)
            ImageDraw.Draw(card).line((360,503,360,570),fill=LIGHT,width=2)
        else:
            txt(card,(360,490),'Six little gardens, one happy post round.',24,SER,INK,'mm')
            caps(card,(226,551),'First-class routes',15)
        button(card,action);scenes[key]=card
    allxy=[]
    for rid,board in enumerate(gardens):
        im=base.copy();d=ImageDraw.Draw(im)
        caps(im,(38,28),'Postal route  %02d / 06'%(rid+1),16)
        txt(im,(35,62),names[rid],45,ITAL,INK,'lt')
        place(im,sized(art['letter'],36,28),558,73)
        txt(im,(631,74),'/',25,SANS,MUTED,'mm')
        d.line((37,126,683,126),fill=LIGHT,width=2)
        used=[i for i,v in enumerate(board) if v!='.'];xx=[i%5 for i in used];yy=[i//5 for i in used]
        sw=min(137,510/max(1,max(xx)-min(xx)));sh=min(142,365/max(1,max(yy)-min(yy)))
        xy=[(round(360+(i%5-(max(xx)+min(xx))/2)*sw),round(389+(i//5-(max(yy)+min(yy))/2)*sh)) for i in range(20)]
        allxy.append(xy)
        for i in used:
            for j in (i+1,i+5):
                if j not in used or (j==i+1 and j//5!=i//5):continue
                x,y=xy[i];ex,ey=xy[j];length=math.hypot(ex-x,ey-y)
                for k in range(0,round(length),11):
                    f=k/length; px,py=x+(ex-x)*f,y+(ey-y)*f
                    d.ellipse((px-2,py-2,px+2,py+2),fill='#887862')
        d.line((37,618,683,618),fill=LIGHT,width=2)
        txt(im,(39,688),'D-pad   Hop',18,BOLD,MUTED,'lm')
        txt(im,(360,688),'B   Undo',18,BOLD,MUTED,'mm')
        txt(im,(681,688),'Start   Pause',18,BOLD,MUTED,'rm')
        scenes['board'+str(rid)]=im
    return art,sprites,scenes,allxy

def save():
    art,sprites,scenes,xy=prepare()
    from check_routes import solve
    par=[len(s) for s in solve()]
    (OUT/'layout.json').write_text(json.dumps({'xy':xy,'par':par}))
    (OUT/'layout.py').write_text('XY = '+repr(xy)+'\nPAR = '+repr(par)+'\n')
    for name,im in {**scenes,**sprites}.items():
        im.save(OUT/(name+'.webp'),lossless=True,method=3)
    (OUT/'assets.json').write_text(json.dumps({'scenes':list(scenes),'sprites':list(sprites)}))
    for side in (480,720):
        records={}
        with open(OUT/('atlas%d.bin'%side),'wb') as out:
            for name,source in {**scenes,**sprites}.items():
                w=max(1,round(source.width*side/720));h=max(1,round(source.height*side/720))
                img=source.resize((w,h),R).convert('RGBA')
                data=np.asarray(img,dtype=np.uint16)
                rgb=(data[:,:,0]>>3)<<11 | (data[:,:,1]>>2)<<5 | data[:,:,2]>>3
                if name in sprites:
                    rgb[data[:,:,3]<125]=0x07e0
                raw=rgb.astype('<u2').tobytes()
                packed=zlib.compress(raw,6)
                records[name]=[out.tell(),len(packed),w,h]
                out.write(packed)
        (OUT/('atlas%d.json'%side)).write_text(json.dumps(records,separators=(',',':')))
    return sprites
if __name__=='__main__':save()
