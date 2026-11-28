"""Package the actual Blender photographs and encode the synchronized long-axis turn."""
from pathlib import Path
import sys, shutil, subprocess, zipfile
from PIL import Image,ImageDraw,ImageFont,ImageOps
work,out=map(Path,sys.argv[1:3])
mode=sys.argv[3]
states=('mounted','bare','loose')
titles=('Frame on','Frame off','Detached frame')
background=(25,70,89); ivory=(246,245,236)
bold='/usr/share/fonts/truetype/lato/Lato-Bold.ttf'
regular='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
def centered_text(canvas,x,y,text,size):
    draw=ImageDraw.Draw(canvas);draw.text((x,y),text,font=ImageFont.truetype(bold,size),anchor='mt',fill=ivory)
def place(canvas,p,bounds):
    x,y,w,h=bounds
    with Image.open(p) as im:
        pic=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
        canvas.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
if mode=='stills':
    dest=out/'stills';dest.mkdir(exist_ok=True)
    source=work/'stills'
    views=['hero','front','back','under-detail','corner',*[f'side-{i}' for i in range(8)]]
    expected=[source/f'{state}-{view}.jpg' for state in states for view in views]
    for p in expected:
        with Image.open(p) as im: im.verify()
        shutil.copyfile(p,dest/f'LAB-40-coral-{p.stem}-r1.jpg')
    with zipfile.ZipFile(out/'LAB-40-coral-full-resolution-r1.zip','w',zipfile.ZIP_STORED) as z:
        for p in sorted(dest.glob('*.jpg')):z.write(p,p.name)
    w,h=1560,850
    overview=Image.new('RGB',(w,h),background)
    for i,title in enumerate(titles):
        centered_text(overview,260+i*520,26,title,31)
    for i,state in enumerate(states[:2]):
        place(overview,source/f'{state}-hero.jpg',(i*520,80,520,750))
    place(overview,source/'loose-hero.jpg',(1052,77,498,382))
    place(overview,source/'loose-under-detail.jpg',(1052,452,498,378))
    overview.save(out/'LAB-40-coral-on-off-r1.jpg',quality=95,subsampling=0)
elif mode=='spin':
    frames=work/'encoded';frames.mkdir(exist_ok=True)
    # Use one photographic exposure per state per angle. Pause briefly at the two faces.
    sequence=[0]*10+list(range(36))+[36]*8+list(range(36,72))+[0]*8
    for j,i in enumerate(sequence):
        sheet=Image.new('RGB',(1440,720),background)
        for col,(state,title) in enumerate(zip(states,titles)):
            centered_text(sheet,col*480+240,11,title,23)
            p=work/'spin'/f'{state}-{i:03}.jpg'
            with Image.open(p) as im:
                assert im.size==(480,670),(state,i)
                sheet.paste(im,(col*480,43))
        sheet.save(frames/f'seq-{j:03}.jpg',quality=94,subsampling=0)
    movie=out/'LAB-40-coral-on-off-360-r1.mp4'
    cmd=['gst-launch-1.0','-q','multifilesrc',f'location={frames}/seq-%03d.jpg','start-index=0',
         f'stop-index={len(sequence)-1}','caps=image/jpeg,framerate=(fraction)12/1','!','jpegdec','!',
         'videoconvert','!','video/x-raw,format=I420,colorimetry=bt709','!','x264enc','pass=qual',
         'quantizer=15','speed-preset=medium','key-int-max=24','threads=8','!',
         'video/x-h264,profile=high','!','h264parse','!','mp4mux','faststart=true','!','filesink',f'location={movie}']
    subprocess.run(cmd,check=True)
    probe=subprocess.check_output(['gst-discoverer-1.0',str(movie)],text=True)
    assert all(s in probe for s in ['H.264','Width: 1440','Height: 720','Frame rate: 12/1']),probe
    print(probe)
else:raise ValueError(mode)
