"""Check the reopened Bambu plate, actual toolpath and process before release."""
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from PIL import Image

project, sliced, result_path, report_path = map(Path,sys.argv[1:])
stats = json.loads(result_path.read_text())
plate, = stats['sliced_plates']
assert stats['return_code'] == 0 and not plate['warning_message']
obj, = plate['objects']
assert obj['name'] == 'Screen and 30 tactile switches'
bounds = obj['bbox']
expected = {'width':80,'depth':163.765,'height':5.41,'z':0}
assert all(abs(bounds[key]-value)<.002 for key,value in expected.items())
assert 0 < bounds['x'] < 256-bounds['width'] and 0 < bounds['y'] < 256-bounds['depth']
settings = {'printer_settings_id':'Bambu Lab P1S 0.4 nozzle','filament_settings_id':['Generic PLA'],
            'curr_bed_type':'Textured PEI Plate','layer_height':'0.16','brim_type':'no_brim',
            'brim_width':'0','enable_support':'0'}
for path in (project,sliced):
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None
        cfg = json.loads(bundle.read('Metadata/project_settings.config'))
        assert all(cfg[k]==v for k,v in settings.items())
        root = ET.fromstring(bundle.read('Metadata/model_settings.config'))
        instance, = root.findall('plate/model_instance')
        uid = instance.find("metadata[@key='identify_id']").get('value')
        mesh, = root.findall('object/part/mesh_stat')
        assert all(int(value)==0 for key,value in mesh.attrib.items() if key!='face_count')
        Image.open(io.BytesIO(bundle.read('Metadata/plate_1.png'))).verify()
        if path == sliced:
            data = bundle.read('Metadata/plate_1.gcode')
            assert hashlib.md5(data).hexdigest() == bundle.read('Metadata/plate_1.gcode.md5').decode().lower().strip()
            info = ET.fromstring(bundle.read('Metadata/slice_info.config'))
            member, = info.findall('plate/object')
            assert member.get('skipped')=='false' and member.get('identify_id')==uid
            assert info.find("plate/metadata[@key='outside']").get('value')=='false'
            assert info.find("plate/metadata[@key='support_used']").get('value')=='false'
            layers = int(re.search(rb'; total layer number: (\d+)',data)[1])
report = {'settings':settings,'layers':layers,'slicer_estimate_seconds':round(plate['total_predication']),
          'material_g':round(plate['filaments'][0]['total_used_g'],2),'objects':plate['objects'],
          'warnings':plate['warning_message']}
report_path.write_text(json.dumps(report,indent=2)+'\n')
print(report['slicer_estimate_seconds'],report['material_g'],layers)
