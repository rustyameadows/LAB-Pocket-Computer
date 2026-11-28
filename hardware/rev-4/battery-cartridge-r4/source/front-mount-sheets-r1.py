"""Pair the 4-inch assembly photographs at their original camera orientations."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'review/front-mount-r1'
paper='#f7f7f2';ink='#212a27'
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size)
def sheet(filename,panels,width,photo_h):
    gap=20;edge=26
    im=Image.new('RGB',(2*width+gap+2*edge,photo_h+176),paper)
    draw=ImageDraw.Draw(im)
    for col,(suffix,title,caption) in enumerate(panels):
        x=edge+col*(width+gap)
        draw.text((x,23),title,fill=ink,font=font(34,True))
        with Image.open(root/f'LAB-40-screen-{suffix}-r1.jpg') as photo:
            scaled=photo.resize((width,photo_h),Image.Resampling.LANCZOS)
            im.paste(scaled,(x,78))
        draw.multiline_text((x,photo_h+98),caption,fill=ink,font=font(23),spacing=5)
    im.save(root/filename,quality=94,subsampling=0)
sheet('LAB-40-front-with-and-without-frame-r1.jpg',[
    ('carrier-installed','Screen in the carrier','The black carrier holds the LCD on the board.'),
    ('frame-installed','Squiggle frame fitted','The coral frame clips to the carrier at four points.')],620,977)
sheet('LAB-40-display-mount-inside-r1.jpg',[
    ('module-underside','Back of the screen and carrier','Two amber tape tabs close the top of the rails.\nThe LCD ribbon folds back from the lower edge.'),
    ('board-under-display','Board beneath the screen','The white horizontal socket near the bottom is J601.\nThe amber flex higher up belongs to the rear camera.')],785,690)
