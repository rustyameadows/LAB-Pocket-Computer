"""Publish the standalone game, MicroPython device kit and editable Studio source."""
import base64
import json
import zipfile
from pathlib import Path
from PIL import Image
from bake import ROOT,CACHE,fit,tile_set
from browser_rules import compile_rules

DIST=ROOT/'dist'
DIST.mkdir(exist_ok=True)
def ink_data():
    palette=['#231c18','#c42a20','#fff1cc','#a48666']
    colors=[tuple(bytes.fromhex(c[1:])) for c in palette]
    alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    shapes={}
    for kind in ['lead0','lead1','baby']:
        for d in range(4):
            k=kind+str(d)
            src=Image.open(CACHE/(k+'.webp')).convert('RGBA')
            side=13 if kind.startswith('lead') else 10
            shapes[k]=fit(src,side,side)
    daisy=tile_set()['daisy']
    shapes['flower']=fit(daisy,14,14);shapes['bigflower']=fit(daisy,34,33)
    widths={};rows={}
    for name,im in shapes.items():
        widths[name]=im.width;scan=[]
        for y in range(im.height):
            row='';x=0;indices=[]
            for r,g,b,a in [im.getpixel((px,y)) for px in range(im.width)]:
                nearest=min(range(4),key=lambda j:sum((p-q)**2 for p,q in zip(colors[j],(r,g,b))))
                indices.append(nearest if a>=120 else -1)
            while x<len(indices):
                end=x+1
                while end<len(indices) and indices[x]==indices[end]:end+=1
                if indices[x]>=0:row+=alphabet[x]+alphabet[end-x]+alphabet[indices[x]]
                x=end
            scan.append(row)
        rows[name]=scan
    return '\n'.join(f'{key} = {value!r}' for key,value in [('PIX',rows),('WIDTH',widths),('COL',palette),('CODE',{s:i for i,s in enumerate(alphabet)})])+'\n'
def archive(path,items):
    with zipfile.ZipFile(path,'w') as z:
        for name,data in items.items():
            info=zipfile.ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
def run():
    source='\n'.join((ROOT/'src'/n).read_text() for n in ['rules.py','draw.py'])
    (CACHE/'game.py').write_text(source)
    (CACHE/'cartridge.py').write_text(source+'\n'+ink_data()+(ROOT/'src/studio.py').read_text())
    bank={k:base64.b64encode((CACHE/(k+'.webp')).read_bytes()).decode() for k in json.loads((CACHE/'assets.json').read_text())}
    html=(ROOT/'web/game.html.in').read_text().replace('ASSETS',json.dumps(bank,separators=(',',':'))).replace('RULES',compile_rules(source))
    (DIST/'LAB-Pocket-Polka-Parade-r3.html').write_text(html)
    files={'game.py':source,'pocket.py':(ROOT/'src/pocket.py').read_bytes(),'README.md':(ROOT/'README-r3.md').read_bytes()}
    for side in (480,720):
        for ext in ('bin','json'):
            p=CACHE/('atlas%d.%s'%(side,ext));files[p.name]=p.read_bytes()
    archive(DIST/'LAB-Pocket-Polka-Parade-device-r3.zip',files)
if __name__=='__main__':run()
