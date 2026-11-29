"""Verify the saved Studio project and its re-slice, including first-layer brims and supports."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from itertools import combinations
from PIL import Image
import hashlib,io,json,re,sys

work,out=map(Path,sys.argv[1:])
stem='LAB-40-Packs-and-Frame-P1S-r1'
result=json.loads((work/'slice/result.json').read_text())
plate,=result['sliced_plates']
expected={r['name'] for r in json.loads((work/'positions.json').read_text())}
assert len(expected)==5 and {v['name'] for v in plate['objects']}==expected
assert result['return_code']==0 and not plate['warning_message']
for row in plate['objects']:
    assert abs(row['bbox']['z'])<.001
for path in (out/(stem+'.3mf'),work/'slice'/(stem+'.gcode.3mf')):
    with ZipFile(path) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['printer_settings_id']=='Bambu Lab P1S 0.4 nozzle'
        assert cfg['curr_bed_type']=='Textured PEI Plate' and cfg['layer_height']=='0.16'
        assert cfg['filament_settings_id']==['Generic PLA'] and cfg['filament_colour']==['#FFFFFF']
        assert cfg['support_on_build_plate_only']=='1' and cfg['enable_support']=='1'
        desc=ET.fromstring(z.read('Metadata/model_settings.config'))
        assert len(desc.findall('plate'))==1
        assert len(desc.findall('plate/model_instance'))==5
        with Image.open(io.BytesIO(z.read('Metadata/plate_1.png'))) as pic: pic.verify()
        if path.name.endswith('.gcode.3mf'):
            g=z.read('Metadata/plate_1.gcode')
            assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
            info=ET.fromstring(z.read('Metadata/slice_info.config')).find('plate')
            assert info.find("metadata[@key='outside']").get('value')=='false'
            assert info.find("metadata[@key='support_used']").get('value')=='true'
            objs=info.findall('object')
            ids={o.get('identify_id'):o.get('name') for o in objs}
            assert set(ids.values())==expected and all(o.get('skipped')=='false' for o in objs)
            active=None
            features={n:set() for n in ids.values()}
            for line in g.splitlines():
                if line.startswith(b'; start printing object, unique label id: '):
                    active=ids[line.split()[-1].decode()]
                elif line.startswith(b'; stop printing object'):
                    active=None
                elif active and line.startswith(b'; FEATURE: '):
                    features[active].add(line[11:].decode().strip())
            assert all('Outer wall' in f for f in features.values())
            assert all('Support interface' in features[n] for n in ('Simpler R2 lid','Dunes lid'))
            features_time=plate['feature_type_times']
            assert features_time['Support']>0 and features_time['Support interface']>0
            bounds={b['name']:b['bbox'] for b in json.loads(z.read('Metadata/plate_1.json'))['bbox_objects']}
            assert set(bounds)==expected
            for x0,y0,x1,y1 in bounds.values():
                assert min(x0,y0,256-x1,256-y1)>2
                assert x0>18 or y0>28
            clearances=[]
            for a,b in combinations(bounds.values(),2):
                clearances.append(max(a[0]-b[2],b[0]-a[2],a[1]-b[3],b[1]-a[3]))
            assert min(clearances)>2
            layers=g.count(b'; CHANGE_LAYER')
            assert layers>70
report=dict(objects=sorted(expected),layers=layers,material='Generic PLA',nozzle_mm=.4,layer_mm=.16,
            bed=cfg['curr_bed_type'],predicted_seconds=round(plate['total_predication']),
            filament_grams=round(plate['filaments'][0]['total_used_g'],2),warnings=plate['warning_message'] or [],
            minimum_first_layer_box_separation_mm=round(min(clearances),2),first_layer_bounds_mm=bounds,
            lids_have_support_interface=True,gcode_checksum_verified=True)
(out/'LAB-40-Packs-and-Frame-slice-check-r1.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
