"""Lay out matching full-CAD renders. Pass the concept output directory as the argument."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1])
fontdir=Path('/usr/share/fonts/truetype/lato')
def font(size,bold=False):
    return ImageFont.truetype(str(fontdir/('Lato-Bold.ttf' if bold else 'Lato-Regular.ttf')),size)
paper=(245,245,238);ink=(36,48,43)
def load(kind,view):
    return Image.open(out/f'LAB-40-Jauch-{kind}-{view}-r1.jpg').convert('RGB')
def photo(sheet,image,location,size):
    sheet.paste(image.resize(size,Image.Resampling.LANCZOS),location)
width=1538; margin=14; gap=10;col=750
sheet=Image.new('RGB',(width,679),paper)
draw=ImageDraw.Draw(sheet)
mount=Image.new('RGB',(width,897),paper);md=ImageDraw.Draw(mount)
for i,kind in enumerate(['hills','dunes']):
    x=margin+i*(col+gap)
    name=kind.capitalize()
    for d in [draw,md]:
        d.text((x+11,12),name,font=font(33,True),fill=ink)
    report=json.loads((out/f'LAB-40-Jauch-{kind}-fit-r1.json').read_text())
    text=f"+{report['rise_over_v4_mm']:.1f} mm at the crest"
    draw.text((x+col-11,25),text,font=font(21),fill=ink,anchor='rm')
    photo(sheet,load(kind,'low'),(x,59),(col,414))
    photo(sheet,load(kind,'profile'),(x,481),(col,194))
    photo(mount,load(kind,'mounted'),(x,59),(col,823))
sheet.save(out/'LAB-40-Jauch-hills-and-dunes-r1.jpg',quality=96,subsampling=0)
mount.save(out/'LAB-40-Jauch-both-mounted-r1.jpg',quality=94,subsampling=0)
