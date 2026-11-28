"""Show the installed and removed rear views at exactly the same optical scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parents[1] / 'review'
photos = [('jauch-rear', 'Pack installed'), ('jauch-whole-pcb', 'Pack removed')]
sheet = Image.new('RGB',(1136,894),'#faf9f6')
title = ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',26)
draw = ImageDraw.Draw(sheet)
for i, (name, label) in enumerate(photos):
    x = 14 + 562*i
    with Image.open(root/f'LAB-40-{name}-v4.jpg') as src:
        im = src.resize((548,801),Image.Resampling.LANCZOS)
    sheet.paste(im,(x,66))
    draw.text((x+7,19),label,font=title,fill='#20231f')
sheet.save(root/'LAB-40-rear-comparison-v4.jpg',quality=93,optimize=True)
