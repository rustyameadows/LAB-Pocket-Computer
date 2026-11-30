"""Crop the letter sheets for in-chat comparison. Run after rendering both pages with pdftoppm."""
from pathlib import Path
import sys
from PIL import Image

prefix, dest = Path(sys.argv[1]), Path(sys.argv[2])
def preview(page, bands, suffix):
    im=Image.open(prefix.parent/(prefix.name+f'-{page}.png')).convert('RGB')
    factor=im.width/279.4
    strips=[im.crop((0,round(a*factor),im.width,round(b*factor))) for a,b in bands]
    result=Image.new('RGB',(im.width,sum(s.height for s in strips)),'white')
    y=0
    for strip in strips:
        result.paste(strip,(0,y));y+=strip.height
    result.save(dest/f'LAB-40-keypad-{suffix}-r2.png',optimize=True)
# Keep the column titles and crop to the lower screen plus the complete keypad at one common scale.
preview(1,[(2,36.5),(97,203)],'comparison')
preview(2,[(2,191)],'faceplates')
