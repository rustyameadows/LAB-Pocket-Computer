"""Publish a self-contained browser game, native RGB565 kit and editable Studio source."""
import base64, json, sys, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
from bake import ROOT, OUT, R, fit, font, image_text, txt, caps, PAPER, INK, RED, SER, SANS, ITAL
from browser_rules import compile_rules
from check_routes import solve

DIST=ROOT/'dist'
DIST.mkdir(exist_ok=True)
def shared_source():
    return (OUT/'layout.py').read_text()+(ROOT/'src/rules.py').read_text()
def studio_ink():
    alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    palette=['#211d17','#bc2923','#f8e1b4','#b8a792']
    colors=[tuple(bytes.fromhex(c[1:])) for c in palette]
    kinds={'idle':(17,14),'proud':(19,15),'fly':(20,17),'poppy':(16,14),'daisy':(17,15),
           'bud':(6,8),'box':(14,17),'home':(19,18),'letter':(9,7)}
    runs,widths={},{}
    for key,size in kinds.items():
        im=fit(Image.open(OUT/(key+'.webp')).convert('RGBA'),*size)
        widths[key]=im.width;rows=[]
        for y in range(im.height):
            pixels=[]
            for x in range(im.width):
                r,g,b,a=im.getpixel((x,y))
                color=min(range(len(colors)),key=lambda k:sum((p-q)**2 for p,q in zip((r,g,b),colors[k])))
                pixels.append(color if a>115 else -1)
            x=0;row=''
            while x<len(pixels):
                end=x+1
                while end<len(pixels) and pixels[end]==pixels[x]:end+=1
                if pixels[x]>=0:row+=alphabet[x]+alphabet[end-x]+alphabet[pixels[x]]
                x=end
            rows.append(row)
        runs[key]=rows
    return ('ABC = '+repr({c:i for i,c in enumerate(alphabet[:30])})+
            '\nPALETTE = '+repr(palette)+'\nINK_WIDTH = '+repr(widths)+'\nINK_RUNS = '+repr(runs)+'\n')

def zipfiles(path,files):
    with zipfile.ZipFile(path,'w') as z:
        for name,raw in files.items():
            info=zipfile.ZipInfo(name,(2020,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED; z.writestr(info,raw)

def run():
    source=shared_source()
    full=source+(ROOT/'src/draw_full.py').read_text()
    (OUT/'game.py').write_text(full)
    (OUT/'cartridge.py').write_text(source+studio_ink()+(ROOT/'src/draw_studio.py').read_text())
    art=json.loads((OUT/'assets.json').read_text())
    images={k:base64.b64encode((OUT/(k+'.webp')).read_bytes()).decode() for k in art['scenes']+art['sprites']}
    html=(ROOT/'web/game.html.in').read_text().replace('ASSET_DATA',json.dumps(images,separators=(',',':'))).replace('SHARED_SOURCE',compile_rules(full))
    (DIST/'LAB-Pocket-Poppy-Post-r1.html').write_text(html)
    files={'game.py':full,'pocket.py':(ROOT/'src/pocket.py').read_bytes(),
           'README.md':(ROOT/'README-r1.md').read_bytes()}
    for side in (480,720):
        for ext in ('bin','json'):
            p=OUT/('atlas%d.%s'%(side,ext));files[p.name]=p.read_bytes()
    zipfiles(DIST/'LAB-Pocket-Poppy-Post-device-r1.zip',files)
    zipfiles(DIST/'LAB-Pocket-Poppy-Post-sprites-r1.zip',{n:(ROOT/'art'/n).read_bytes() for n in ('garden-r1.png','courier-r1.png','prompts-r1.md')})
    book=Image.new('RGB',(1500,651),PAPER)
    trip=Image.open(ROOT/'art/concepts-r1.png')
    ideas=[('Poppy Post','Plan a route over folding poppies.','Gather every letter and fly it home.'),
          ('Polka Parade','Lead the little ones through a daisy.','Each new arrival lengthens the line.'),
          ('Dewdrop Derby','Nudge a giant dewdrop up a leaf.','Bank it off the veins into blossom cups.')]
    for i,(name,a,b) in enumerate(ideas):
        x=i*500;w=trip.width//3
        pic=trip.crop((i*w+3,0,(i+1)*w-3,trip.height)).resize((500,500),R);book.paste(pic,(x,0))
        txt(book,(x+22,519),name,39,ITAL,INK,'lt')
        txt(book,(x+23,581),a,19,SANS,INK,'lt');txt(book,(x+23,610),b,19,SANS,INK,'lt')
    book.save(DIST/'LAB-Pocket-Ladybug-concepts-r1.jpg',quality=93,subsampling=0)
    (OUT/'solutions.json').write_text(json.dumps(solve()))
if __name__=='__main__':run()
