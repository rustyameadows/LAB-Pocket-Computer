"""Place the unchanged studio views side by side at the same scale."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
from zipfile import ZIP_DEFLATED,ZipFile
previous,current=map(Path,sys.argv[1:])
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
new=[(current,'hills','r4','Simpler R2'),(current,'dunes','r4','Dunes')]

def sheet(choices,path):
    width=780
    canvas=Image.new('RGB',(width*len(choices)+8*(len(choices)-1),477),'#edf1ec')
    draw=ImageDraw.Draw(canvas)
    for i,(folder,kind,rev,title) in enumerate(choices):
        x=i*(width+8)
        draw.text((x+16,7),title,font=font,fill='#26392e')
        with Image.open(folder/f'LAB-40-Jauch-{kind}-low-{rev}.jpg') as photo:
            canvas.paste(photo.resize((width,430),Image.Resampling.LANCZOS),(x,44))
    canvas.save(path,quality=94,subsampling=0)

sheet(new,current/'LAB-40-Jauch-two-surfaces-r4.jpg')
sheet([(previous,'matched','r2','Original R2'),*new],current/'LAB-40-Jauch-versus-original-r4.jpg')
for folder,kind,rev,_ in new:
    with ZipFile(folder/f'LAB-40-Jauch-{kind}-pair-{rev}.zip','w',ZIP_DEFLATED,compresslevel=6) as archive:
        for part in ('lid','tray'):
            path=folder/f'LAB-40-Jauch-{kind}-{part}-{rev}.stl'
            archive.write(path,path.name)
