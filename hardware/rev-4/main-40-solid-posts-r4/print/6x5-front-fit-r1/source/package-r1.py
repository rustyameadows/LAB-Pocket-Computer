"""Give the single Bambu plate a useful name and previews of the actual STL."""
import io
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageOps

native, render, project, preview = map(Path, sys.argv[1:])
photo = Image.open(render).convert('RGB')

def thumbnail(size):
    canvas = Image.new('RGB', (size, size), photo.getpixel((0, 0)))
    scaled = ImageOps.contain(photo, (size, size), Image.Resampling.LANCZOS)
    canvas.paste(scaled, ((size-scaled.width)//2, (size-scaled.height)//2))
    buf = io.BytesIO()
    canvas.save(buf, 'PNG')
    return buf.getvalue()

def set_value(element, key, value):
    tag = element.find(f"metadata[@key='{key}']")
    if tag is None:
        tag = ET.SubElement(element, 'metadata', key=key)
    tag.set('value', value)

with ZipFile(native) as source, ZipFile(project, 'x', ZIP_DEFLATED) as result:
    settings = 'Metadata/model_settings.config'
    root = ET.fromstring(source.read(settings))
    plate, = root.findall('plate')
    obj, = root.findall('object')
    instance, = plate.findall('model_instance')
    assert instance.find("metadata[@key='object_id']").get('value') == obj.get('id')
    set_value(obj, 'name', 'Screen and 30 tactile switches')
    set_value(plate, 'plater_name', 'Pocket 4-inch front - 6 by 5')
    updates = {}
    for key, path, size in [('thumbnail_file','Metadata/plate_1.png',512),
                            ('thumbnail_small_file','Metadata/plate_1_small.png',128)]:
        updates[path] = thumbnail(size)
        set_value(plate, key, path)
    updates[settings] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    for path in source.namelist():
        if path not in updates:
            result.writestr(path, source.read(path))
    for path, data in updates.items():
        result.writestr(path, data)
ImageOps.contain(photo, (460,560), Image.Resampling.LANCZOS).save(preview, quality=92)
