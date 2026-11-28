"""Pair matching camera exposures without cropping or retouching either frame."""
import sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
out=Path(sys.argv[1]); fonts=Path('/usr/share/fonts/truetype/lato')
title=ImageFont.truetype(str(fonts/'Lato-Bold.ttf'),34)
sub=ImageFont.truetype(str(fonts/'Lato-Regular.ttf'),22)
for view,dims,description in [('installed',(620,915),('1.85 mm above glass','5.89 mm at highest crest')),
                              ('edge',(720,500),('Open sides','Wraparound skirt')),
                              ('face',(650,650),('Low, planar face','Rolled, variable-height crown'))]:
    w,h=dims
    sheet=Image.new('RGB',(w*2+8,h+96),'#f5f2ed')
    for i,(name,label) in enumerate([('flat','Flat squiggle'),('sculpted','Sculpted wave')]):
        x=(w+8)*i
        draw=ImageDraw.Draw(sheet);draw.text((x+22,12),label,font=title,fill='#232522')
        draw.text((x+23,53),description[i],font=sub,fill='#535551')
        im=Image.open(out/f'LAB-40-{name}-{view}-swap-r1.jpg')
        sheet.paste(ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS),(x,96))
    sheet.save(out/f'LAB-40-two-frames-{view}-r1.jpg',quality=94,subsampling=0,optimize=True)
