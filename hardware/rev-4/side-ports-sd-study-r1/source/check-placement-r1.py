"""Recheck clearances in the serialized KiCad placement inventory. Uses Shapely."""
from pathlib import Path
import json,sys
from shapely.geometry import Point,Polygon,box
from shapely.affinity import rotate
out=Path(sys.argv[1]);d=json.loads((out/'validation/placement-data-r1.json').read_text())
p={ref:Polygon(v['polygon']).buffer(0) for ref,v in d.items()}
changed=set(json.loads((out/'source/support-positions-r1.json').read_text()))|{'J3','J4','LS1','LS2','J5','MK2','LED12','J801','J802'}
for r in changed:
 for s,v in d.items():
  if s!=r and v['side']==d[r]['side']:
   assert p[r].intersection(p[s]).area < 1e-6,(r,s)
def pads(ref):
 return {t['n']:t['net'] for t in d[ref]['pads'] if t['n']}
expected={'1':'SD_EXT_CS_N','2':'BUS_MOSI','3':'GND','4':'3V3','5':'BUS_CLK','6':'GND','7':'BUS_MISO','8':'SD_EXT_DAT1','9':'SD_EXT_DAT2','10':'','11':'SD_EXT_DET_N','SH':'GND'}
assert pads('J4')==expected
assert pads('J3')=={'1':'SD_INT_DAT2','2':'SD_INT_CS_N','3':'BUS_MOSI','4':'3V3','5':'BUS_CLK','6':'GND','7':'BUS_MISO','8':'SD_INT_DAT1','9':'SD_INT_DET_N','10':'GND','SH':'GND'}
for letter,ref,io in [('A','J801',[8,9,10,11,40,41,42,43]),('B','J802',[12,13,14,15,46,47,44,45])]:
 ns=pads(ref);assert [ns[str(i)] for i in range(1,11)]==['GND',*[f'EXP_GP{n}' for n in io],f'EXP_{letter}_3V3']
assert d['J801']['xy'][1]==d['J802']['xy'][1]==(d['LED2']['xy'][1]+d['LED3']['xy'][1])/2
assert d['LS1']['xy'][1]==d['LS2']['xy'][1]
camera=[box(6.65,32.65,11.35,47.35),box(11.35,36.75,35.75,43.25),box(35.5,35.5,44.5,44.5)]
for r in changed:
 if d[r]['side']=='rear':assert all(p[r].intersection(q).area < 1e-6 for q in camera),r
def copper(t):
 x,y=t['xy'];w,h=t['size'];return rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),t['angle'],origin=(x,y))
h42=Point(d['H42']['xy']).buffer(1.05)
rf=box(36.35,1.15,43.65,6.65)
lands=[copper(t) for t in d['J4']['pads'] if t['n']]
report={'same_face_courtyard_overlaps_for_changed_refs':0,'seen_camera_keepout_intersections_for_changed_rear_refs':0,'checked_native_footprints':len(d),'changed_footprints_checked':len(changed),'electrical_pad_mapping_verified':True,'net_connectivity_routed':False,
        'external_card_projection_mm':11-4.65,'internal_seated_card_inside_glass_outline_mm':round(77.415-75.7,3),'internal_socket_to_panel_nominal_mm':3.15-1.42,'internal_card_to_nominal_panel_with_1.77mm_card_envelope_mm':3.15-1.77,
        'H42_NPTH_to_nearest_J4_copper_land_mm':round(min(h42.distance(q) for q in lands),3),'J4_copper_land_to_GNSS_antenna_keepout_mm':round(min(rf.distance(q) for q in lands),3),
        'courtyard_edge_gap_mm':{a+' / '+b:round(p[a].distance(p[b]),3) for a,b in [('J4','U701'),('J4','LED12'),('LS1','J5'),('LS2','U701')]}}
(out/'validation/fit-check-r1.json').write_text(json.dumps(report,indent=2)+'\n')
