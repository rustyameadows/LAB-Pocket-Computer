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
    (DIST/'LAB-Pocket-Poppy-Post-r2.html').write_text(html)
    files={'game.py':full,'pocket.py':(ROOT/'src/pocket.py').read_bytes(),
           'README.md':(ROOT/'README-r2.md').read_bytes()}
    for side in (480,720):
        for ext in ('bin','json'):
            p=OUT/('atlas%d.%s'%(side,ext));files[p.name]=p.read_bytes()
    zipfiles(DIST/'LAB-Pocket-Poppy-Post-device-r2.zip',files)
    (OUT/'solutions.json').write_text(json.dumps(solve()))
if __name__=='__main__':run()
