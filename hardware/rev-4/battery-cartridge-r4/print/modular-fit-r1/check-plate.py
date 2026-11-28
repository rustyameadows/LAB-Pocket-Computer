"""Check Bambu's reopened project, simulated object positions and the actual extrusion file."""
import hashlib,io,itertools,json,re,sys
from pathlib import Path
from xml.etree import ElementTree as E
from zipfile import ZipFile
from PIL import Image
w,out=map(Path,sys.argv[1:])
report=json.loads((w/'slice/result.json').read_text())
p,=report['sliced_plates']
expected={'PCB front','PCB rear with camera','4 inch screen','Hidden screen carrier','Alignment pin A','Alignment pin B'}
assert report['return_code']==0 and not p['warning_message'] and {x['name'] for x in p['objects']}==expected
boxes=[obj['bbox'] for obj in p['objects']]
for b in boxes:
    assert abs(b['z'])<1e-5 and b['x']>=2 and b['y']>=2 and b['x']+b['width']<=254 and b['y']+b['depth']<=254
for a,b in itertools.combinations(boxes,2):
    assert max(a['x']-b['x']-b['width'],b['x']-a['x']-a['width'],a['y']-b['y']-b['depth'],b['y']-a['y']-a['depth'])>4
for file in [out/'LAB-40-fit-kit-P1S-r1.3mf',w/'slice/LAB-40-fit-kit-P1S-r1.gcode.3mf']:
    with ZipFile(file) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['printer_settings_id']=='Bambu Lab P1S 0.4 nozzle' and cfg['filament_settings_id']==['Generic PLA']
        assert cfg['curr_bed_type']=='Textured PEI Plate' and cfg['layer_height']=='0.16'
        model=E.fromstring(z.read('Metadata/model_settings.config'))
        ids=[entry.find("metadata[@key='identify_id']").get('value') for entry in model.findall('plate/model_instance')]
        assert len(set(ids))==6
        with Image.open(io.BytesIO(z.read('Metadata/plate_1.png'))) as pic: pic.verify()
        if file.name.endswith('.gcode.3mf'):
            code=z.read('Metadata/plate_1.gcode')
            assert hashlib.md5(code).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
            actual=set(re.findall(rb'; start printing object, unique label id: (\d+)',code))
            assert actual=={i.encode() for i in ids}
            obs=E.fromstring(z.read('Metadata/slice_info.config')).findall('.//object')
            assert len(obs)==6 and all(o.get('skipped')=='false' for o in obs)
            print('layers:',code.count(b'; CHANGE_LAYER'),'objects:',len(obs))
print('seconds:',round(p['total_predication']),'grams:',round(p['filaments'][0]['total_used_g'],2))
