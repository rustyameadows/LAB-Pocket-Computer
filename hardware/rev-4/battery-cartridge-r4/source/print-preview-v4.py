"""Draw the three oriented print meshes and embed the preview in the editable P1S project."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
import io,struct,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
bg='#e8e8e1'
im=Image.new('RGB',(1500,820),bg);draw=ImageDraw.Draw(im)
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size)
draw.text((65,40),'4-inch Pocket  /  Jauch pack fit',font=font(39,True),fill='#25302f')
draw.text((66,104),'P1S    ·    0.4 mm nozzle    ·    0.16 mm layers    ·    Generic PLA',font=font(25),fill='#414d48')
for n,(part,label) in enumerate([('tray','Tray'),('lid','Lid'),('dummy','Inert pouch gauge')]):
    raw=(root/'mechanical'/f'jauch-{part}-v4.stl').read_bytes()
    t=np.array([struct.unpack_from('<9f',raw,j+12) for j in range(84,len(raw),50)]).reshape(-1,3,3)
    if part=='lid': t[:,:,1:]*=-1
    t[:,:,2]-=t[:,:,2].min()
    normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-8)
    # Orthographic studio view of the actual build orientation.
    u=np.array([.989,.148,0]);v=np.array([-.128,.859,.497]);eye=np.cross(u,v)
    px=t@u*4.45+264+485*n;py=428-t@v*4.45
    col=np.clip((normal@np.array([-.32,.25,.91]))*.32+.67,.37,1)
    for j in np.argsort(t.mean(axis=1)@eye):
        if normal[j]@eye<0:continue
        color=tuple(int(c*col[j]) for c in (229,232,222))
        draw.polygon(list(zip(px[j],py[j])),fill=color)
    draw.text((260+485*n,713),label,font=font(31,True),fill='#25302f',anchor='mt')
out=root/'print'
im.save(out/'LAB-40-Jauch-P1S-plate-v4.jpg',quality=92)
def thumb(px):
    m=im.copy();m.thumbnail((px,px));canvas=Image.new('RGB',(px,px),bg);canvas.paste(m,((px-m.width)//2,(px-m.height)//2))
    f=io.BytesIO();canvas.save(f,format='PNG');return f.getvalue()
with ZipFile(sys.argv[1]) as src,ZipFile(out/'LAB-40-Jauch-pack-fit-P1S-v4.3mf','w',ZIP_DEFLATED) as z:
    m=ET.fromstring(src.read('Metadata/model_settings.config'))
    plate=m.find('plate');plate.find("metadata[@key='plater_name']").set('value','Pocket Jauch battery fit V4')
    ET.SubElement(plate,'metadata',key='thumbnail_file',value='Metadata/plate_1.png')
    if not plate.findall('model_instance'):
        for obj in m.findall('object'):
            ident=obj.get('id');inst=ET.SubElement(plate,'model_instance')
            for key,val in [('object_id',ident),('instance_id','0'),('identify_id',str(int(ident)*2+4))]:ET.SubElement(inst,'metadata',key=key,value=val)
    for name in src.namelist():
        z.writestr(name,ET.tostring(m,encoding='utf-8',xml_declaration=True) if name=='Metadata/model_settings.config' else src.read(name))
    for px,suffix in [(512,''),(128,'_small')]:z.writestr('Metadata/plate_1'+suffix+'.png',thumb(px))
