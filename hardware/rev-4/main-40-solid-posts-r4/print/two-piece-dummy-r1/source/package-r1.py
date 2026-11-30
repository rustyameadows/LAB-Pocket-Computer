"""Name the two-part plate and use the print mesh render as its Bambu Studio thumbnail."""
import io,sys
from pathlib import Path
from xml.etree import ElementTree as E
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image,ImageOps
work,out=map(Path,sys.argv[1:])
photo=Image.open(work/"plate.png").convert("RGB")
def thumb(size):
    canvas=Image.new("RGB",(size,size),photo.getpixel((0,0)))
    scaled=ImageOps.contain(photo,(size,size),Image.Resampling.LANCZOS)
    canvas.paste(scaled,((size-scaled.width)//2,(size-scaled.height)//2))
    b=io.BytesIO();canvas.save(b,"PNG");return b.getvalue()
def meta(el,key,value):
    tag=el.find(f"metadata[@key='{key}']")
    if tag is None:tag=E.SubElement(el,"metadata",key=key)
    tag.set("value",value)
with ZipFile(work/"native/R4Dummy.3mf") as src, ZipFile(out/"LAB-40-R4-two-piece-P1S-r1.3mf","x",ZIP_DEFLATED) as dest:
    model=E.fromstring(src.read("Metadata/model_settings.config"))
    plate=model.find("plate");objects=model.findall("object")
    assert len(objects)==2
    meta(plate,"plater_name","Pocket R4 - screen on, pack off")
    meta(plate,"thumbnail_file","Metadata/plate_1.png")
    meta(plate,"thumbnail_small_file","Metadata/plate_1_small.png")
    if not plate.findall("model_instance"):
        for ob in objects:
            inst=E.SubElement(plate,"model_instance")
            ident=ob.get("id")
            for k,v in (("object_id",ident),("instance_id","0"),("identify_id",str(2*int(ident)+4))):meta(inst,k,v)
    for n in src.namelist():
        if n in ("Metadata/plate_1.png","Metadata/plate_1_small.png"):continue
        data=E.tostring(model,encoding="utf-8",xml_declaration=True) if n=="Metadata/model_settings.config" else src.read(n)
        dest.writestr(n,data)
    dest.writestr("Metadata/plate_1.png",thumb(512))
    dest.writestr("Metadata/plate_1_small.png",thumb(128))
photo.save(out/"LAB-40-R4-two-piece-plate-r1.jpg",quality=92)
