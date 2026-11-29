"""Create matched-scale sheets from the final mounted and pack-only render files."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1])
kinds=(('retrofit','Lid for your V4 tray'),('matched','New lid and tray'))
fonts=Path('/usr/share/fonts/truetype/lato')
bold=ImageFont.truetype(str(fonts/'Lato-Bold.ttf'),34)
light=ImageFont.truetype(str(fonts/'Lato-Regular.ttf'),23)
paper=(245,245,238);ink=(36,48,43);cell=750
def pic(kind,view,width):
    path=out/f'LAB-40-Jauch-{kind}-{view}-r2.jpg'
    im=Image.open(path).convert('RGB')
    return im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
def sheet(views,slug):
    pairs=[[(kind,pic(kind,view,cell)) for kind,_ in kinds] for view in views]
    height=63+sum(row[0][1].height+8 for row in pairs)
    canvas=Image.new('RGB',(1538,height),paper);d=ImageDraw.Draw(canvas)
    for i,(kind,label) in enumerate(kinds):
        x=14+i*(cell+10)
        data=json.loads((out/f'LAB-40-Jauch-{kind}-fit-r2.json').read_text())
        d.text((x+10,11),label,font=bold,fill=ink)
        d.text((x+cell-10,29),f"{data['peak_above_pcb_mm']:.1f} mm peak depth",font=light,fill=ink,anchor='rm')
    y=60
    for row in pairs:
        for i,(_,image) in enumerate(row):
            canvas.paste(image,(14+i*(cell+10),y))
        y+=row[0][1].height+8
    canvas.save(out/f'LAB-40-Jauch-wrap-{slug}-r2.jpg',quality=96,subsampling=0)
sheet(['low','profile'],'comparison')
sheet(['mounted'],'on-pocket')
