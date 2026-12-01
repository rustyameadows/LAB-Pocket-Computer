"""Check the exported KiCad circuit and an ideal active-low matrix scan."""
import argparse,itertools,json,xml.etree.ElementTree as ET
from pathlib import Path
def run(netlist):
 xml=ET.parse(netlist); circuits={}
 for net in xml.findall('.//nets/net'):
  for p in net.findall('node'): circuits[p.get('ref'),p.get('pin')]=net.get('name')
 diode_pins={p.get('num'):p.get('name') for lib in xml.findall('.//libparts/libpart') if lib.get('part')=='D_Small' for p in lib.findall('pins/pin')}
 assert diode_pins['1'].split('_')[0]=='K' and diode_pins['2'].split('_')[0]=='A'
 cols=[circuits['U4',str(p)] for p in [13,14,15,16,17,19]];rows=[circuits['U4',str(p)] for p in [4,5,6,7,20]]
 assert len(set(cols+rows))==11
 switches=[]; diodes={}; allkeys=range(1,31)
 for i in allkeys:
  sw='SW'+str(i if i<=20 else i+1);d='D'+str(i if i<17 else i+1 if i<=20 else i+80)
  pair=circuits[sw,'1'],circuits[sw,'2'];switches.append(pair)
  diodes[circuits[d,'2']]=circuits[d,'1']
  assert pair[0] in diodes
  pullup=['R1','R2','R3','R4','R29','R201'][(i-1)%6]
  assert {circuits[pullup,'1'],circuits[pullup,'2']}=={'3V3',cols[(i-1)%6]}
 assert len(diodes)==len(switches)==30
 result={}
 for n in (1,2,3,30):
  count=0
  for keys in itertools.combinations(allkeys,n):
   # Propagate low backwards through each forward diode, in both directions through pressed switches.
   observed=set()
   for rowindex,row in enumerate(rows):
    low={row}
    while True:
     old=len(low);low.update(anode for anode,cathode in diodes.items() if cathode in low)
     for key in keys:
      a,b=switches[key-1]
      if a in low or b in low:low.update([a,b])
     if len(low)==old:break
    observed.update(rowindex*6+i+1 for i,col in enumerate(cols) if col in low)
   assert observed==set(keys),(keys,observed)
   count+=1
  result[str(n)]=count
 return {'U4':'PCA9555','row_pins':[4,5,6,7,20],'column_pins':[13,14,15,16,17,19],'tested_chords_by_keys_down':result,'scan':'Selected row low, all other rows high-impedance. Columns pulled high. No debounce, diode-drop, timing, supply-voltage or hardware measurements in this logical model.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 d=run(a.netlist);a.output.write_text(json.dumps(d,indent=2)+'\n');print(d)
