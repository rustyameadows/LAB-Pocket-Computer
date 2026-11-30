"""Pair the installed-pack exterior views without cropping either camera frame."""
from pathlib import Path
import sys
from PIL import Image

folder=Path(sys.argv[1])/'review'
views=[]
for name in ('shell','detail'):
    src=Image.open(folder/f'LAB-40-triple-reed-{name}-r12.jpg').convert('RGB')
    views.append(src.resize((round(src.width*600/src.height),600),Image.Resampling.LANCZOS))
gap=6
sheet=Image.new('RGB',(sum(im.width for im in views)+gap,600),(234,233,228))
sheet.paste(views[0],(0,0));sheet.paste(views[1],(views[0].width+gap,0))
sheet.save(folder/'LAB-40-triple-reed-wrap-review-r12.jpg',quality=94,subsampling=0)
