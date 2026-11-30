"""Validate native project membership, placement and the printer payload after reopening."""
import hashlib, io, json, re, shutil,sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from PIL import Image
work,out=map(Path,sys.argv[1:])
result=json.loads((work/"slice/result.json").read_text())
p,=result['sliced_plates']
assert result["return_code"]==0 and not p["warning_message"],p["warning_message"]
names={"Front - screen and keypad","Rear - camera and mounts"}
assert {x["name"] for x in p["objects"]}==names and len(p["objects"])==2
bbox=[x["bbox"] for x in p["objects"]]
for b in bbox:
    assert abs(b["z"])<.001 and b["x"]>2 and b["y"]>2 and b["x"]+b["width"]<254 and b["y"]+b["depth"]<254
a,b=sorted(bbox,key=lambda x:x["x"])
assert b["x"]-a["x"]-a["width"]>4
project=out/"LAB-40-R4-two-piece-P1S-r1.3mf"
sliced=work/"slice/LAB-40-R4-two-piece-P1S-r1.gcode.3mf"
for path in [project,sliced]:
    with ZipFile(path) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read("Metadata/project_settings.config"))
        assert [cfg[k] for k in ("printer_settings_id","filament_settings_id","curr_bed_type","layer_height","enable_support")]==["Bambu Lab P1S 0.4 nozzle",["Generic PLA"],"Textured PEI Plate","0.16","0"]
        root=ET.fromstring(z.read("Metadata/model_settings.config"))
        instances=root.findall("plate/model_instance")
        ids={i.find("metadata[@key='identify_id']").get("value") for i in instances}
        assert len(ids)==2 and len(root.findall("plate"))==1
        assert {o.find("metadata[@key='name']").get("value") for o in root.findall("object")}==names
        Image.open(io.BytesIO(z.read("Metadata/plate_1.png"))).verify()
        if path==sliced:
            data=z.read("Metadata/plate_1.gcode")
            assert hashlib.md5(data).hexdigest()==z.read("Metadata/plate_1.gcode.md5").decode().lower().strip()
            assert {v.decode() for v in re.findall(rb'; start printing object, unique label id: (\d+)',data)}==ids
            objs=ET.fromstring(z.read("Metadata/slice_info.config")).findall(".//object")
            assert len(objs)==2 and all(o.get("skipped")=="false" for o in objs)
            layer_count=int(re.search(rb'; total layer number: (\d+)',data)[1])
report={"geometry":json.loads((work/"geometry.json").read_text()),"mounted_pack_fit":json.loads((work/"fit.json").read_text()),
        "plate":{"printer":cfg['printer_settings_id'],"filament":cfg['filament_settings_id'][0],
                 "layer_height_mm":float(cfg['layer_height']),"support":False,"objects":p['objects'],
                 "slicer_warnings":p["warning_message"],"slice_layers":layer_count,"slicer_seconds":round(p["total_predication"]),
                 "filament_grams":round(p["filaments"][0]["total_used_g"],2)}}
shutil.copy2(sliced,out/sliced.name)
(out/"LAB-40-R4-dummy-checks-r1.json").write_text(json.dumps(report,indent=2)+"\n")
print(report['plate'])
