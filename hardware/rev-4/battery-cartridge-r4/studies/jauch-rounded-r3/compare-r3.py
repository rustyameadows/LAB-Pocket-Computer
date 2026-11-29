"""Make the review pair from the unchanged R2 camera and the equivalent R3 camera."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
previous, current = map(Path,sys.argv[1:])
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
pair=Image.new('RGB',(1872,557),'#edf1ec')
draw=ImageDraw.Draw(pair)
for column,(where,version,title) in enumerate(((previous,'r2','R2   Previous matched pack'),(current,'r3','R3   Softened corners'))):
    x=column*936
    draw.text((x+20,12),title,font=font,fill='#29382e')
    with Image.open(where/f'LAB-40-Jauch-matched-low-{version}.jpg') as frame:
        pair.paste(frame.resize((928,512),Image.Resampling.LANCZOS),(x,45))
pair.save(current/'LAB-40-Jauch-corner-comparison-r3.jpg',quality=94,subsampling=0)
