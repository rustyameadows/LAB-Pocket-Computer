"""Confirm the reopened plate and actual P1S job contain all six printed objects."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from PIL import Image
import hashlib, io, itertools,json,re,shutil,sys
work,out=map(Path,sys.argv[1:])
native=json.loads((work/"slice/result.json").read_text())
p,=native["sliced_plates"]
items=json.loads((work/"items.json").read_text());expected={i["name"] for i in items}
assert native["return_code"]==0 and not p["warning_message"] and len(p["objects"])==6
assert {o["name"] for o in p["objects"]}==expected
for row in p["objects"]:
    a=row["bbox"]
    assert abs(a['z'])<.001 and a['x']>=2 and a['y']>=2 and a['x']+a['width']<254 and a['y']+a['depth']<254
for a,b in itertools.combinations([o['bbox'] for o in p["objects"]],2):
    assert max(a['x']-b['x']-b['width'],b['x']-a['x']-a['width'],a['y']-b['y']-b['depth'],b['y']-a['y']-a['depth'])>4
fname="LAB-40-Dunes-M2-fit-P1S-r1.gcode.3mf"
for file in (out/"LAB-40-Dunes-M2-fit-P1S-r1.3mf",work/"slice"/fname):
    with ZipFile(file) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read("Metadata/project_settings.config"))
        assert cfg["printer_settings_id"]=="Bambu Lab P1S 0.4 nozzle" and cfg["filament_settings_id"]==["Generic PLA"]
        assert cfg["curr_bed_type"]=="Textured PEI Plate" and cfg["layer_height"]=="0.16"
        meta=E.fromstring(z.read("Metadata/model_settings.config"))
        assert len(meta.findall("plate"))==1
        for ob in meta.findall("object"):
            name=ob.find("metadata[@key='name']").get("value")
            assert ob.find("metadata[@key='enable_support']").get('value')==('1' if name=="Dunes lid" else '0')
        ids={e.find("metadata[@key='identify_id']").get("value") for e in meta.findall("plate/model_instance")}
        assert len(ids)==6
        Image.open(io.BytesIO(z.read("Metadata/plate_1.png"))).verify()
        if file.name==fname:
            code=z.read("Metadata/plate_1.gcode")
            assert hashlib.md5(code).hexdigest()==z.read("Metadata/plate_1.gcode.md5").decode().strip().lower()
            assert {x.decode() for x in re.findall(rb'; start printing object, unique label id: (\d+)',code)}==ids
            obj=E.fromstring(z.read("Metadata/slice_info.config")).findall(".//object")
            assert len(obj)==6 and all(o.get("skipped")=="false" for o in obj)
report=json.loads((work/"fit.json").read_text())
report['slice']={'names':sorted(expected),'seconds':round(p['total_predication']),'grams':round(p['filaments'][0]['total_used_g'],2),'supports':'Dunes lid only','warnings':p['warning_message']}
(out/'LAB-40-Dunes-M2-fit-checks-r1.json').write_text(json.dumps(report,indent=2)+'\n')
shutil.copy2(work/"slice"/fname,out/fname)
print(report['slice'])
