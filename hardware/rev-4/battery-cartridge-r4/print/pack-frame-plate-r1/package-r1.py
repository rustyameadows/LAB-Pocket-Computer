"""Attach the actual five-part preview and explicit plate membership to Studio's headless export."""
import io,json,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as E
from PIL import Image,ImageOps
w,out=map(Path,sys.argv[1:])
photo=Image.open(w/'plate.png').convert('RGB')
def thumb(n):
    pic=ImageOps.contain(photo,(n,n),Image.Resampling.LANCZOS)
    frame=Image.new('RGB',(n,n),photo.getpixel((0,0)))
    frame.paste(pic,((n-pic.width)//2,(n-pic.height)//2))
    b=io.BytesIO();frame.save(b,'PNG');return b.getvalue()
with ZipFile(w/'native/Native.3mf') as src, ZipFile(out/'LAB-40-Packs-and-Frame-P1S-r1.3mf','x',ZIP_DEFLATED) as dst:
    desc=E.fromstring(src.read('Metadata/model_settings.config'))
    plate=desc.find('plate')
    def meta(el,k,v):
        field=el.find(f"metadata[@key='{k}']")
        if field is None:E.SubElement(el,'metadata',key=k,value=v)
        else:field.set('value',v)
    meta(plate,'plater_name','Jauch packs and sculpted frame')
    meta(plate,'thumbnail_file','Metadata/plate_1.png')
    meta(plate,'thumbnail_small_file','Metadata/plate_1_small.png')
    objects=desc.findall('object')
    assert len(objects)==5
    if not plate.findall('model_instance'):
        for ob in objects:
            inst=E.SubElement(plate,'model_instance')
            ident=ob.get('id')
            for k,v in [('object_id',ident),('instance_id','0'),('identify_id',str(2*int(ident)+4))]:meta(inst,k,v)
    for fn in src.namelist():
        if fn in ('Metadata/plate_1.png','Metadata/plate_1_small.png'):continue
        data=src.read(fn)
        if fn=='Metadata/project_settings.config':
            settings=json.loads(data);settings['filament_colour']=['#FFFFFF']
            data=json.dumps(settings,ensure_ascii=False).encode()
        if fn=='Metadata/model_settings.config':data=E.tostring(desc,encoding='utf-8',xml_declaration=True)
        dst.writestr(fn,data)
    dst.writestr('Metadata/plate_1.png',thumb(512))
    dst.writestr('Metadata/plate_1_small.png',thumb(128))
photo.thumbnail((1150,940))
photo.save(out/'LAB-40-Packs-and-Frame-plate-r1.jpg',quality=94)
