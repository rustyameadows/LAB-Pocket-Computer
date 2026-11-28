#!/usr/bin/python3
"""Render Pocket screens and optionally compare every pixel against Unix MicroPython."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image,ImageDraw,ImageFont
from desktop import Surface
from visual import Canvas
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"tests"))
from scenes import SCENES,scene

PICK=("clock-dial","weather","inbox","camera","battery-history","color","comms-echo","timer",
      "calc","pong","snake","keys")
TITLES=("Clock","Weather","Notifications","Camera","Battery","Color Explorer","Comms",
        "Chronograph","Calculator","Orbit Pong","Grid Snake","Key Matrix")
SCENE_LABELS = (
    "App index", "Clock · Digital", "Clock · Dial", "Clock · Day map", "Weather · Now",
    "Weather · Forecast", "Notifications · Inbox", "Notifications · Reader", "Comms · Thread",
    "Comms · Delivery", "Battery · Gauge", "Battery · History", "Camera · Viewfinder",
    "Camera · Review", "Color Explorer", "Chronograph · Stopwatch", "Chronograph · Countdown",
    "Calculator", "Key Matrix", "Orbit Pong", "Grid Snake", "Weather · Disconnected",
    "Battery · Disconnected", "Camera · Disconnected", "Notifications · Empty", "Comms · Offline",
)


def gallery(folder):
    """An offline gallery with both original physical-panel PNGs available to save."""
    cards = []
    for name, title in zip(SCENES, SCENE_LABELS):
        variants = []
        for size in (480, 720):
            filename = "%s-%d.png" % (name, size)
            data = base64.b64encode((folder / filename).read_bytes()).decode("ascii")
            variants.append('<a class="p%d" download="%s" href="data:image/png;base64,%s"></a>'
                            % (size, filename, data))
        cards.append('<figure>%s<figcaption>%s</figcaption></figure>' % ("".join(variants), title))
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LAB Pocket · Screen gallery</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f7f1;color:#181b15;font:16px system-ui,sans-serif}
main{max-width:1480px;margin:auto;padding:clamp(16px,3vw,48px)}header{border-top:5px solid #e1ff12;border-bottom:1px solid #535a50;padding:16px 0}
h1{font-size:clamp(28px,4vw,52px);margin:0 0 8px;letter-spacing:-.04em}p{margin:0;color:#535b4c}
fieldset{border:0;margin:16px 0;padding:0;display:flex;gap:16px}legend{padding:0 0 6px}
input{accent-color:#e1ff12}label{cursor:pointer}section{display:grid;gap:24px 16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,256px),1fr))}
figure{margin:0}figure a{display:block;background:#0a0c0a;border:1px solid #c1c6ba}
a:focus-visible{outline:3px solid #e1ff12}figure img{display:block;width:100%;height:auto}
dialog{background:#f7f7f1;color:#171b15;border:1px solid #94998c;padding:12px;max-width:95vw;max-height:95vh;box-sizing:border-box}
dialog::backdrop{background:#0a100ae6}dialog nav{display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:8px}
dialog button,dialog a{color:inherit;font:inherit}dialog img{display:block;margin:auto;max-width:none}dialog .frame{max-width:90vw;max-height:78vh;overflow:auto}
figcaption{padding-top:6px;font-weight:600}.p720,.large .p480{display:none}.large .p720{display:block}
</style><main><header><h1>Pocket screen gallery</h1><p>26 states from the running apps. Open a screen to inspect its native pixels or download its PNG.</p></header>
<fieldset><legend>Panel size</legend><label><input type="radio" name="panel" value="480"> 480 × 480</label>
<label><input type="radio" name="panel" checked value="720"> 720 × 720</label></fieldset><section>"""
    script = """</section></main><dialog><nav><strong></strong><a>Save PNG</a><button type="button">Close</button></nav><div class="frame"><img alt=""></div></dialog><script>
const modal=document.querySelector('dialog');document.body.classList.add('large');
modal.querySelector('button').onclick=()=>modal.close();
for(const a of document.querySelectorAll('figure a')){const img=new Image();img.loading='lazy';img.width=img.height=Number(a.className.slice(1));
img.alt=a.parentElement.querySelector('figcaption').textContent+' at '+img.width+' pixels';img.src=a.href;a.append(img);
a.onclick=(e)=>{e.preventDefault();const full=modal.querySelector('img');full.src=a.href;full.alt=img.alt;
modal.querySelector('strong').textContent=img.alt;const save=modal.querySelector('a');save.href=a.href;save.download=a.download;modal.showModal()}}
for(const input of document.querySelectorAll('input'))input.onchange=()=>document.body.classList.toggle('large',input.value==='720');
</script></html>"""
    (folder / "LAB-Pocket-screen-gallery-r1.html").write_text(page + "".join(cards) + script, encoding="utf-8")


def contact(frames,destination):
    # The white margin and captions belong to the contact sheet, outside device pixels.
    tile=320
    sheet=Image.new("RGB",(4*(tile+20)+20,3*(tile+44)+24),"#f1f2ec")
    draw=ImageDraw.Draw(sheet)
    try:
        face=ImageFont.truetype("DejaVuSans.ttf",16)
    except OSError:
        face=ImageFont.load_default()
    for i,(name,title) in enumerate(zip(PICK,TITLES)):
        x=20+(i%4)*(tile+20);y=14+(i//4)*(tile+44)
        sheet.paste(frames[name].resize((tile,tile), Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+tile+5),title,font=face,fill="#131710")
    sheet.save(destination)


def render(folder,micropython=None):
    folder.mkdir(parents=True,exist_ok=True)
    observed={}
    frames={}
    with tempfile.TemporaryDirectory() as temp:
        if micropython:
            env={**os.environ,"MICROPYPATH":str(ROOT)+":"+str(ROOT/"tests")}
            subprocess.run([str(micropython.resolve()),"-X","heapsize=8M",str(ROOT/"tests/board_frames.py"),temp],
                           env=env,check=True,timeout=180)
        for size in (480,720):
            surface=Surface(size)
            canvas=Canvas(surface,size)
            for name in SCENES:
                scene(name).draw(canvas)
                stem="%s-%d" % (name,size)
                if micropython:
                    raw=(Path(temp)/(stem+".raw")).read_bytes()
                    if len(raw)!=size*size*2 or surface.packed()!=raw:
                        raise ValueError("MicroPython pixels differ: "+stem)
                    observed[stem]=hashlib.sha256(raw).hexdigest()
                panel=surface.panel(size)
                panel.save(folder/(stem+".png"))
                if size==720:
                    frames[name]=panel
    contact(frames,folder/"LAB-Pocket-suite-contact-r1.png")
    gallery(folder)
    if observed:
        (folder/"pixel-checks-r1.json").write_text(json.dumps(dict(renderer="Native MicroPython RGB565",layout_units=[240,240],
                  panels=[480,720],frame_sha256=observed),indent=2)+"\n")
    print(len(frames),"states captured at both panel sizes")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--micropython",type=Path)
    args=p.parse_args()
    render(args.folder,args.micropython)
