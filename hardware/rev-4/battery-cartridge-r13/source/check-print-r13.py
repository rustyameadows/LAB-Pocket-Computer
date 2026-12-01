"""Measure extruded support paths in the Dunes lid coordinate system."""
from pathlib import Path
from collections import Counter
import json, math,re
from zipfile import ZipFile
import numpy as np
import hashlib,sys
from xml.etree import ElementTree as ET
root=Path(sys.argv[1])
project=next((root/'print').glob('*-r13.3mf'))
with ZipFile(project) as bundle:
    settings=ET.fromstring(bundle.read('Metadata/model_settings.config'))
    obj=next(o for o in settings.findall('object') if o.find("metadata[@key='name']").get('value').startswith('Dunes'))
    assert obj.find("metadata[@key='support_type']").get('value')=='tree(manual)'
    inst=next(i for i in settings.findall('plate/model_instance') if i.find("metadata[@key='object_id']").get('value')==obj.get('id'))
    lid_label=inst.find("metadata[@key='identify_id']").get('value')
    model=ET.fromstring(bundle.read('3D/3dmodel.model'))
    item=next(i for i in model.findall('.//{*}build/{*}item') if i.get('objectid')==obj.get('id'))
    transform=np.array(item.get('transform').split(),dtype=float)
    shift=np.array([float(obj.find(f"part/metadata[@key='source_offset_{k}']").get('value')) for k in 'xyz'])
    data={'xyz':transform[9:],'linear':transform[:9].reshape(3,3)}
    lid_file=next(v.lstrip('/') for k,v in next(o for o in model.findall('.//{*}resources/{*}object') if o.get('id')==obj.get('id')).find('.//{*}component').attrib.items() if k.endswith('}path'))
    lidxml=ET.fromstring(bundle.read(lid_file))
    verts=np.array([[float(t.get(k)) for k in 'xyz'] for t in lidxml.iterfind('.//{*}vertex')])
    assert abs(np.min((verts@data['linear']+data['xyz'])[:,2]))<.002
    cfg=json.loads(bundle.read('Metadata/project_settings.config'))
    assert len(settings.findall('plate/model_instance'))==2 and bundle.testzip() is None
    for o in settings.findall('object'):
        stat=o.find('part/mesh_stat');assert all(int(v)==0 for k,v in stat.attrib.items() if k!='face_count')
p=root/'slice/plate_1.gcode'
word=re.compile(r'([XYZIJE])([-+]?\d*\.?\d+)')
paths=[];face=[];footprint=[]
feat='';obj='';x=y=z=0.;counts=Counter()
with p.open() as file:
    for raw in file:
        line=raw.rstrip()
        if line.startswith('; FEATURE: '):feat=line[11:];continue
        if line.startswith('; OBJECT_ID: '):obj=line[13:];continue
        if line.startswith('; CHANGE_LAYER'):feat='';obj='';continue
        if not line.startswith(('G0 ','G1 ','G2 ','G3 ')): continue
        cmd,l=line.split(' ',1);args={k:float(v) for k,v in word.findall(l.split(';',1)[0])}
        nx,ny,nz=args.get('X',x),args.get('Y',y),args.get('Z',z)
        isprint=('X' in args or 'Y' in args) and args.get('E',0)>0
        if isprint and (feat.startswith('Support') or (obj==lid_label and z<.201 and feat in ('Outer wall','Inner wall','Bottom surface'))):
            if 'I' in args or 'J' in args:
                cx,cy=x+args.get('I',0),y+args.get('J',0)
                a0=math.atan2(y-cy,x-cx);a1=math.atan2(ny-cy,nx-cx)
                sweep=(a1-a0)%(2*math.pi) if cmd=='G3' else -((a0-a1)%(2*math.pi))
                rad=math.hypot(x-cx,y-cy)
                a=np.linspace(a0,a0+sweep,max(2,math.ceil(abs(sweep)*rad/.20)+1))
                pts=np.column_stack((cx+rad*np.cos(a),cy+rad*np.sin(a),np.linspace(z,nz,len(a))))
            else:
                pts=np.linspace((x,y,z),(nx,ny,nz),max(2,math.ceil(math.hypot(nx-x,ny-y)/.20)+1))
            if feat.startswith('Support'):
                counts[obj]+=1
                paths.append(pts)
                if feat=='Support interface':face.append(pts)
            else: footprint.append(pts)
        x,y,z=nx,ny,nz
offset=np.array([*map(float,cfg['extruder_offset'][0].split('x')),0.])
def local(p):return (np.vstack(p)+offset-data['xyz'])@data['linear'].T+shift
def gap_to_box(p,lo,hi):return np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0),axis=1).min()
support_bed=np.vstack(paths)+offset
lo=support_bed.min(axis=0)[:2];hi=support_bed.max(axis=0)[:2]
assert (lo>0).all() and (hi<256).all()
sc=json.loads((root/'slice/result.json').read_text())['sliced_plates'][0]
for o in sc['objects']:
    if o['name']=='Dunes shell R13':continue
    b=o['bbox']; ll=np.array([b['x'],b['y']]);hh=ll+[b['width'],b['depth']]
    assert np.maximum(lo-hh,ll-hi).max()>2,(o['name'],lo,hi)
assert set(counts)=={lid_label} and paths and face and footprint
a=local(face)
distance={}
for x,y in [(-17,48.3),(17,-48.3)]:
    distance[str((x,y))+' end countersink']=round(float(gap_to_box(a,[x-1.65,y-.8,3.14],[x+1.65,y+.8,6.45])),3)
for y in (44.2,-45.4):
    distance[str(y)+' pill and bore']=round(float(gap_to_box(a,[-3.05,y-1.56,9.2],[3.05,y+1.56,11.5])),3)
layer_span=np.ptp(np.vstack(footprint),axis=0).round(2).tolist()
res=json.loads((root/'slice/result.json').read_text())
assert res['return_code']==0 and not sc['warning_message']
assert 'Brim' not in sc['feature_type_times'] and cfg['brim_type']=='no_brim' and cfg['brim_width']=='0'
assert sc['times']['support_tree_generate_time']>0 and sc['times']['support_normal_generate_time']==0
assert len(sc['objects'])==2 and all(abs(o['bbox']['z'])<(.10 if o['name']=='Dunes shell R13' else .002) for o in sc['objects'])
assert all(o['bbox']['x']>0 and o['bbox']['x']+o['bbox']['width']<256 and o['bbox']['y']>0 and o['bbox']['y']+o['bbox']['depth']<256 for o in sc['objects'])
with ZipFile(next((root/'slice').glob('*.gcode.3mf'))) as sliced:
    code=sliced.read('Metadata/plate_1.gcode')
    assert sliced.testzip() is None and hashlib.md5(code).hexdigest()==sliced.read('Metadata/plate_1.gcode.md5').decode().lower().strip()
    assert set(re.findall(rb'; start printing object, unique label id: (\d+)',code))=={b'8',b'12'}
    assert b'; FEATURE: Brim' not in code
with ZipFile(Path(sys.argv[2])) as prior:
    old=json.loads(prior.read('Metadata/project_settings.config'))
    assert all(cfg[k]==v for k,v in old.items() if 'speed' in k or 'acceleration' in k)
report={'printer':cfg['printer_settings_id'],'filament':cfg['filament_settings_id'],'layer_mm':cfg['layer_height'],
        'time_minutes':round(sc['total_predication']/60,1),'filament_g':round(sc['filaments'][0]['total_used_g'],2),
        'supported_part':'Dunes shell R13','base_support_extrusions':0,'brim_extrusions':0,'lid_short_edge_angle_deg':65,
        'warnings':sc['warning_message'],'slicer_reported_mesh_repairs':0,'lid_first_layer_xy_span_mm':layer_span[:2],
        'support_interface_centerline_to_fastener_envelopes_mm':distance}
print(json.dumps(report,indent=2))
(root/'validation/plate-check-r13.json').write_text(json.dumps(report,indent=2)+'\n')
assert min(distance.values())>.65
