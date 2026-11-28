"""Add an oriented part preview and plate name to a native Bambu Studio project."""
import sys,io,json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from PIL import Image,ImageDraw
src,mesh,out=map(Path,sys.argv[1:4])
t=trimesh.load_mesh(mesh,process=True); v=t.vertices.copy()
back=np.array([.36,-.76,1.45]);back/=np.linalg.norm(back)
right=np.cross([0,1,0],back);right/=np.linalg.norm(right)
up=np.cross(back,right)
vp=np.column_stack((v@right,-v@up))
scale=930/np.ptp(vp,axis=0).max()
pts=(vp-(vp.min(axis=0)+vp.max(axis=0))/2)*scale+512
ns=t.face_normals
light=np.array([-.48,-.47,.74])
col=128+np.maximum(0,ns@light)*113
im=Image.new('RGB',(1024,1024),'#353b3d');d=ImageDraw.Draw(im)
for index in np.argsort((v@back)[t.faces].mean(axis=1)):
    if ns[index]@back<=0:continue
    c=int(col[index]);d.polygon([tuple(q) for q in pts[t.faces[index]]],fill=(c,c,min(c+1,255)))
def png(size):
    b=io.BytesIO();im.resize((size,size),Image.Resampling.LANCZOS).save(b,format='PNG');return b.getvalue()
with ZipFile(src) as z,ZipFile(out,'w',ZIP_DEFLATED) as dest:
    for n in z.namelist():
        data=z.read(n)
        if n=='Metadata/model_settings.config':
            tree=ET.fromstring(data);plate=tree.find('plate')
            assert len(plate.findall('model_instance'))==1
            plate.find("metadata[@key='plater_name']").set('value',mesh.stem)
            ET.SubElement(plate,'metadata',key='thumbnail_file',value='Metadata/plate_1.png')
            data=ET.tostring(tree,encoding='utf-8',xml_declaration=True)
        if n=='Metadata/project_settings.config':
            j=json.loads(data);j['filament_colour']=['#FFFFFF'];data=json.dumps(j,indent=2)
        dest.writestr(n,data)
    dest.writestr('Metadata/plate_1.png',png(512))
    dest.writestr('Metadata/plate_1_small.png',png(128))
