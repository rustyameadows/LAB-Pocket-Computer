"""Audit the locked PCB, pair physical placements to the BOM, and verify plot outputs."""
import collections
import csv
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
root = Path(__file__).resolve().parents[1]
netlist, positions, plot_dir = map(Path, sys.argv[1:])
project = root / '40'
pcb = next(project.glob('*.kicad_pcb'))
base = next((root.parent / 'battery-shell-r1/electrical/40').glob('*.kicad_pcb'))
b = k.LoadBoard(str(pcb))
old = k.LoadBoard(str(base))
xml = ET.parse(netlist)
elements = xml.findall('.//components/comp')
nets = xml.findall('.//nets/net')
xy = lambda p: [round(k.ToMM(p.x),6),round(k.ToMM(p.y),6)]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def pose(f):
    return [*xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayerName()]
current = {f.GetReference():f for f in b.GetFootprints()}
prior = {f.GetReference():f for f in old.GetFootprints()}
assert current.keys()==prior.keys()
moved = {r:{'before':pose(prior[r]),'after':pose(f)} for r,f in current.items() if pose(prior[r])!=pose(f)}
fixed = sorted(r for r in current if re.fullmatch(r'(?:J|SW|LED|LS|MK|H|W|TP|ANT)\d+|U701', r))
assert not set(moved).intersection(fixed)
def cutlines(board):
    return sorted((t.GetShapeStr(),xy(t.GetStart()),xy(t.GetEnd()),xy(t.GetArcMid()) if t.GetShape()==k.SHAPE_T_ARC else []) for t in board.GetDrawings() if t.GetLayer()==k.Edge_Cuts)
assert cutlines(old)==cutlines(b)
expected_posts = {'H41','H42','H43'}
hardware = {r for r,f in current.items() if not f.IsDNP() and not f.IsExcludedFromBOM() and r not in ('W905','W906')}
groups = collections.defaultdict(list)
files = set()
catalog = collections.defaultdict(set)
history=root.parents[1]/'rev-3a/sourcing/LAB-Pocket-R3A-prototype-stock-audit-r1.csv'
with history.open() as inp:
    for row in csv.DictReader(inp):
        key=row['Release BOM part number'].strip()
        if key==row['JLC catalog model'].strip() and re.fullmatch(r'C\d+',row['JLC ID']):
            catalog[key].add(row['JLC ID'])
for ref in sorted(hardware):
    f=current[ref]
    mpn=f.GetFieldText('MPN')
    path=Path(f.GetFieldText('Datasheet').replace('${KIPRJMOD}',str(project))).resolve()
    assert path.is_file() and path.read_bytes()[:4]==b'%PDF',(ref,path)
    files.add(str(path))
    assert mpn,(ref, f.GetValue())
    sku=f.GetFieldsText().get('LCSC','')
    provenance='Footprint' if sku else ''
    if not sku and len(catalog[mpn])==1:
        sku=next(iter(catalog[mpn]));provenance='Exact MPN in archived R3A catalog audit'
    groups[(mpn,f.GetValue(),sku,provenance,str(f.GetFPID().GetLibItemName()))].append(ref)
a=root/'assembly'
with (a/'LAB-40-locked-r1-board-BOM.csv').open('w') as handle:
    w=csv.writer(handle);w.writerow(['Assembly','Manufacturer part number','Value','LCSC ID','Catalog ID source','Footprint','Quantity','References'])
    for props,refs in sorted(groups.items()):
        w.writerow(['Hand-fit after reflow' if set(refs)<= {'LS1','LS2'} else 'Board assembly',*props,len(refs),', '.join(refs)])
with positions.open() as inp, (a/'LAB-40-locked-r1-board-centroids-mm.csv').open('w') as out:
    reader=csv.DictReader(inp);writer=csv.DictWriter(out,fieldnames=reader.fieldnames);writer.writeheader()
    exported=set()
    for row in reader:
        ref=row['Ref']
        if ref not in hardware:continue
        assert ref not in exported
        writer.writerow(row);exported.add(ref)
    assert hardware-exported=={'LS1','LS2'} and not exported-hardware,(hardware-exported,exported-hardware)
assert expected_posts<=hardware
board_drc=json.loads((root/'validation/DRC-r1.json').read_text())
erc=json.loads((root/'validation/ERC-r1.json').read_text())
assert not board_drc['unconnected_items'] and not board_drc['violations'] and not board_drc['schematic_parity']
assert not any(sh['violations'] for sh in erc['sheets'])
assert not json.loads(pcb.with_suffix('.kicad_pro').read_text())['board']['design_settings']['drc_exclusions']
tracks=list(b.GetTracks())
vias=[t for t in tracks if isinstance(t,k.PCB_VIA)]
copper=[t for t in tracks if not isinstance(t,k.PCB_VIA)]
assert b.GetCopperLayerCount()==8
assert all(t.GetViaType()==k.VIATYPE_THROUGH for t in vias)
assert not any(t.GetLayer()==k.In1_Cu for t in copper)
def sampled_return(net,layer,ref):
    zones=[z for z in b.Zones() if z.GetNetname()=='GND' and z.IsOnLayer(ref) and not z.GetIsRuleArea()]
    missed=total=0
    for t in copper:
        if t.GetNetname()!=net or t.GetLayer()!=layer:continue
        p=t.GetStart();q=t.GetEnd();length=k.ToMM(t.GetLength());steps=max(1,math.ceil(length/.10))
        for i in range(steps):
            mix=(i+.5)/steps
            at=k.VECTOR2I(round(p.x*(1-mix)+q.x*mix),round(p.y*(1-mix)+q.y*mix))
            total+=length/steps
            if not any(z.HitTestFilledArea(ref,at,0) for z in zones):missed+=length/steps
    return dict(net=net,track_layer=b.GetLayerName(layer),reference_layer=b.GetLayerName(ref),total_mm=round(total,3),outside_ground_fill_mm=round(missed,3))
samples=[sampled_return(n,la,ref) for n,la,ref in [('USB_D_P',k.B_Cu,k.In6_Cu),('USB_D_N',k.B_Cu,k.In6_Cu),('RF_FEED_50R',k.In2_Cu,k.In1_Cu),('RF_FEED_50R',k.In2_Cu,k.In3_Cu)]]
files_plot=sorted(p for p in plot_dir.iterdir() if p.is_file())
assert len(files_plot)==18
functions=[re.search(r'%TF.FileFunction,([^*]+)',p.read_text()).group(1) for p in files_plot if p.suffix=='.gbr']
assert {s.split(',')[1] for s in functions if s.startswith('Copper,')}=={f'L{i}' for i in range(1,9)}
for p in files_plot:
    if p.suffix in ('.gbr','.drl'): assert p.read_text().rstrip().endswith('M02*' if p.suffix=='.gbr' else 'M30'),p
    if p.suffix=='.drl':assert re.search(r'^X[-\d.]+Y[-\d.]+',p.read_text(),re.M)
zip_path=root/'fabrication/LAB-40-locked-r1-Gerber-drill.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files_plot:z.write(p,p.name)
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
docs_missing=[c.get('ref') for c in elements if not c.findtext('datasheet') and not c.findtext('fields/field[@name="Datasheet"]')]
assert all(r.startswith('TP') for r in docs_missing)
l7=collections.defaultdict(float)
for t in copper:
    if t.GetLayer()==k.In6_Cu:l7[t.GetNetname()]+=k.ToMM(t.GetLength())
report={'pcb_sha256':sha(pcb),'gerber_drill_zip_sha256':sha(zip_path),'kicad':k.Version(),'board_outline_mm':[80,163.765],'thickness_mm':k.ToMM(b.GetDesignSettings().GetBoardThickness()),'copper_layers':b.GetCopperLayerCount(),'edge_geometry_compared':True,'frozen_placement_refs':fixed,'support_changes':dict(sorted(moved.items())),'schematic_functional_multi_pin_nets':sum(len(n.findall('node'))>1 for n in nets),'schematic_intentional_single_pin_nets':sum(len(n.findall('node'))==1 for n in nets),'footprints':len(current),'placed_components':len(hardware),'machine_centroids':len(exported),'board_bom_rows':len(groups),'placed_parts_local_datasheet_files':len(files),'offboard_assembly':sorted(c.get('ref') for c in elements if c.get('ref') not in current),'copper_segments':len(copper),'through_vias':len(vias),'smallest_drill_mm':min(k.ToMM(t.GetDrillValue()) for t in vias),'smallest_via_land_mm':min(k.ToMM(t.GetWidth(k.F_Cu)) for t in vias),'smallest_trace_mm':min(k.ToMM(t.GetWidth()) for t in copper),'L2_signal_tracks':0,'L7_routed_mm_by_net':{n:round(v,3) for n,v in sorted(l7.items())},'reference_copper_centerline_sampling_maximum_step_mm':.10,'reference_copper_sampling':samples,'gerber_file_functions':functions,'plot_and_drill_files':[p.name for p in files_plot]}
(root/'validation/routing-audit-r1.json').write_text(json.dumps(report,indent=2)+'\n')
print('Validated',len(hardware),'placements,',len(groups),'BOM rows,',len(vias),'vias,',len(moved),'support movements,',len(fixed),'fixed items;',len(files_plot),'archive members.')
