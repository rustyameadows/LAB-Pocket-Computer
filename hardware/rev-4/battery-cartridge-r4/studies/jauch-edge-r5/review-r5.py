"""Create review sheets from the actual matched cameras; package the verified STLs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys
from PIL import Image, ImageFont, ImageDraw

old, out = map(Path,sys.argv[1:])
paper='#f1f3ef'
ink='#29362e'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
styles=(('hills','Simpler R2'),('dunes','Dunes'))

def photos(rows,label):
    width,gap=702,8
    col_widths=2*width+gap
    sheet=Image.new('RGB',(col_widths,45+sum(h+gap for _,h in rows)-gap),paper)
    draw=ImageDraw.Draw(sheet)
    for col,(style,header) in enumerate(styles):
        x=col*(width+gap)
        draw.text((x+13,6),header,font=font,fill=ink)
        y=45
        for shot,h in rows:
            with Image.open(out/f'LAB-40-Jauch-{style}-{shot}-r5.jpg') as photo:
                # Pad to the common column width so the complete board stays in frame.
                photo.thumbnail((width,h),Image.Resampling.LANCZOS)
                sheet.paste(photo,(x+(width-photo.width)//2,y+(h-photo.height)//2))
            y+=h+gap
    sheet.save(out/f'LAB-40-Jauch-{label}-r5.jpg',quality=94,subsampling=0)

def edge_detail():
    sheet=Image.new('RGB',(1108,453),paper)
    draw=ImageDraw.Draw(sheet)
    for i,(src,rev,title) in enumerate(((old,'r4','Previous edge'),(out,'r5','Revised edge'))):
        x=i*558
        draw.text((x+13,6),title,font=font,fill=ink)
        with Image.open(src/f'LAB-40-Jauch-hills-low-{rev}.jpg') as photo:
            detail=photo.crop((27,164,467,488)).resize((550,405),Image.Resampling.LANCZOS)
            sheet.paste(detail,(x,45))
    sheet.save(out/'LAB-40-Jauch-edge-before-after-r5.jpg',quality=95,subsampling=0)

photos([('mounted-reverse',430),('mounted',665)],'installed-angles')
photos([('low',387),('reverse',476),('end',314),('profile',182)],'pack-angles')
photos([('mounted-rear',813)],'rear-pair')
edge_detail()
for style,_ in styles:
    bundle=out/f'LAB-40-Jauch-{style}-pair-r5.zip'
    with ZipFile(bundle,'w',ZIP_DEFLATED,compresslevel=6) as archive:
        for part in ('lid','tray'):
            model=out/f'LAB-40-Jauch-{style}-{part}-r5.stl'
            archive.write(model,model.name)
    with ZipFile(bundle) as archive:
        assert len(archive.namelist())==2 and archive.testzip() is None
