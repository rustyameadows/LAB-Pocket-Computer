"""Separate real single-ended electrical nets from KiCad's explicit no-connect pins."""
import sys,json
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
d=ET.parse(sys.argv[1]);components={c.get('ref'):c for c in d.findall('.//components/comp')}
nets=d.findall('.//nets/net');unused=defaultdict(list);orphans=[]
for n in nets:
    name=n.get('name');nodes=n.findall('node')
    if len(nodes)!=1:continue
    p=nodes[0];ref=p.get('ref')
    if name.startswith('unconnected-'):unused[ref].append([p.get('pin'),p.get('pinfunction')])
    else:orphans.append([name,ref,p.get('pin')])
assert not orphans,orphans
required=['U1','U2','U31','U32','U11','U12','U13','U14','U18','U19','U601','U701','J801','J802','J905','J601','J501','J1','J3','J4','MK1','MK2','MK3','MK4']
assert all(ref in components for ref in required)
def members(name):
    return sorted(p.get('ref')+'.'+p.get('pin') for n in nets if n.get('name')==name for p in n.findall('node'))
signals=['USB_D_P','USB_D_N','PACK_POS','PACK_TS','TEMP_OK','CHG_CE_N','BUS_CLK','SD_INT_CS_N','SD_EXT_CS_N','RP_CS_N','PDM_CLK','PDM_A','PDM_B','GPS_TX_TO_RP','RP_TX_TO_GPS','LCD_PCLK','LCD_DE','CAM_PCLK','RGB_DATA_3V3','EXP_A_3V3','EXP_B_3V3']
assert sum(ref.startswith('LED') and ref[3:].isdigit() for ref in components)==32
out={'electrical_nets':len(nets),'dangling_named_single_pin_nets':orphans,'intentional_one_pin_nets':dict(sorted(unused.items())),'device_spot_checks':{n:members(n) for n in signals},'led_count':32,'microphones':['MK1','MK2','MK3','MK4']}
(root/'validation/pin-audit-r1.json').write_text(json.dumps(out,indent=2)+'\n')
