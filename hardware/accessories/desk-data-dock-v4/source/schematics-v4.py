"""Build the dock, routed strip and Pocket interface sheets with local KiCad symbols.

All nets use global labels so the Pocket sheet can also be instantiated in the
full schematic. Each entry gives the manufacturer's pin number, name and net.
"""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import json
import math

root = Path(__file__).resolve().parents[1]
ecad = root/'electrical'
symbols = {}
q = json.dumps
sot = 'Package_TO_SOT_SMD:'
qfn = 'Package_DFN_QFN:'
local = 'LAB-Dock-v4:'
R = 'Resistor_SMD:R_0603_1608Metric'
C = 'Capacitor_SMD:C_0603_1608Metric'
locked = '${KIPRJMOD}/../../../rev-4/locked-40-r1/datasheets/'
new = '${KIPRJMOD}/../references/'
v1 = '${KIPRJMOD}/../../desk-charge-dock-v1/references/'
def uid(key):
    return str(uuid5(NAMESPACE_URL, 'lab-pocket-usb-dock-v4/'+key))
def effect(size=1, just='', hidden=False):
    return f'(effects (font (size {size} {size})) '+(f'(justify {just}) ' if just else '')+('(hide yes)' if hidden else '')+')'
def prop(k,v,x,y,hidden=False):
    return f'(property {q(k)} {q(v)} (at {x:.3f} {y:.3f} 0) {effect(1,hidden=hidden)})'
# Parallel supply pads have one driver designation per physical output.
roles={
    'USB4110':{'A4':'power_out','A1':'power_out'},
    'CCsink':{'3':'input','4':'input','6':'open_collector','7':'open_collector','8':'open_collector','9':'open_collector','10':'power_in','11':'input','12':'power_in'},
    'Limiter':{'1':'power_in','2':'open_collector','3':'input','4':'power_in','7':'power_out'},
    'PowerMux':{'1':'power_in','2':'power_out','3':'power_in','4':'input','5':'input','6':'passive','8':'open_collector'},
    'LDO':{'1':'power_in','2':'power_in','3':'input','5':'power_out'},
    'Inverter':{'2':'input','3':'power_in','4':'output','5':'power_in'},
    'USBswitch':{'5':'power_in','6':'input','9':'input','10':'power_in'},
    'ChgModeSwitch':{'2':'power_in','5':'power_in','6':'input'},
    'NMOS':{'1':'input'},
}
def symbol(kind, pins):
    pairs = math.ceil(len(pins)/2)
    height = (pairs+1)*1.27
    body = [f'(symbol "{kind}" (pin_names (offset 0.5)) (in_bom yes) (on_board yes)',
            prop('Reference','U',0,height+4),prop('Value',kind,0,height+2),
            f'(symbol "{kind}_0_1" (rectangle (start -8.89 {height}) (end 8.89 {-height}) (stroke (width .254) (type default)) (fill (type background))))',
            f'(symbol "{kind}_1_1"']
    positions = []
    for i,(number,name,_) in enumerate(pins):
        left = i<pairs
        x = -11.43 if left else 11.43
        y = height-2.54*(i%pairs+1)
        positions.append((x,y,left))
        role=roles.get(kind,{}).get(number,'passive')
        body.append(f'(pin {role} line (at {x} {y:.3f} {0 if left else 180}) (length 2.54) (name {q(name)} {effect(.95)}) (number {q(number)} {effect(.85)}))')
    definition = '\n'.join(body)+'))'
    assert symbols.setdefault(kind,definition)==definition
    return definition,positions,height

class Sheet:
    def __init__(self,name,title):
        self.name=name
        self.title=title
        self.root=uid(name)
        self.parts={}
        self.used={}
        self.elements=[]
    def part(self,ref,value,kind,pins,fp='',doc=''):
        assert ref not in self.parts
        index=len(self.parts)
        x=round((46+100*(index%4))/1.27)*1.27
        y=round((41+36*(index//4))/1.27)*1.27
        self.parts[ref]=pins
        definition,positions,h=symbol(kind,pins)
        self.used[kind]=definition.replace(f'(symbol "{kind}"', f'(symbol "LABDock:{kind}"',1)
        bom='no' if kind in ('Harness','Lands') else 'yes'
        self.elements.append(f'(symbol (lib_id "LABDock:{kind}") (at {x:.3f} {y:.3f} 0) (unit 1) (in_bom {bom}) (on_board yes) (uuid {uid(self.name+ref)}) '+prop('Reference',ref,x,y-h-4)+prop('Value',value,x,y-h-2)+prop('Footprint',fp,x,y,True)+prop('Datasheet',doc,x,y,True)+f'(instances (project "{self.name}" (path "/{self.root}" (reference "{ref}") (unit 1)))))')
        for (number,_,net),(dx,dy,left) in zip(pins,positions):
            px,py=x+dx,y-dy
            key=self.name+ref+'/'+number
            if not net:
                self.elements.append(f'(no_connect (at {px:.3f} {py:.3f}) (uuid {uid(key+"nc")}))')
                continue
            ex=px+(-2.54 if left else 2.54)
            self.elements.append(f'(wire (pts (xy {px:.3f} {py:.3f})(xy {ex:.3f} {py:.3f})) (stroke (width 0) (type default)) (uuid {uid(key+"wire")}))')
            self.elements.append(f'(global_label {q(net)} (shape bidirectional) (at {ex:.3f} {py:.3f} {180 if left else 0}) {effect(.9,"right" if left else "left")} (uuid {uid(key+"label")}))')
    def passive(self,ref,value,a,b):
        cap=ref.startswith('C')
        doc=locked+({'1u':'C0603C105K8PACTU.pdf','100n':'C0603C104K5RACTU.pdf'}[value] if cap else 'CRCW0603.pdf')
        self.part(ref,value,'Capacitor' if cap else 'Resistor',[('1','1',a),('2','2',b)],C if cap else R,doc)
    def save(self):
        text=f'(kicad_sch (version 20250114) (generator eeschema) (uuid {self.root}) (paper "A3") (title_block (title {q(self.title)}) (rev "V4 engineering prototype") (company "LAB Pocket Computer"))\n(lib_symbols '+'\n'.join(self.used.values())+')\n'+'\n'.join(self.elements)+')\n'
        (ecad/(self.name+'.kicad_sch')).write_text(text)
        project=ecad/(self.name+'.kicad_pro')
        if not project.exists():
            project.write_text(json.dumps({'meta':{'filename':project.name,'version':1}},indent=2)+'\n')

def pins(spec):
    return [(str(i),name,net if net!='-' else None) for i,(name,net) in enumerate([t.split(':',1) for t in spec.split()],1)]
def mos(s,ref,g,d):
    s.part(ref,'2N7002-7-F','NMOS',pins(f'G:{g} S:GND D:{d}'),sot+'SOT-23',locked+'2N7002.pdf')
def inv(s,ref,a,y,rail):
    s.part(ref,'SN74LVC1G04DBVR','Inverter',pins(f'NC:- A:{a} GND:GND Y:{y} VCC:{rail}'),sot+'SOT-23-5',locked+'SN74LVC1G04.pdf')
def ldo(s,ref,src,rail):
    s.part(ref,'TLV75533PDBVR','LDO',pins(f'IN:{src} GND:GND EN:{src} NC:- OUT:{rail}'),sot+'SOT-23-5',locked+'TLV755P.pdf')
def esd(s,ref,dp,dm):
    s.part(ref,'TPD2EUSB30DRTR','ESD',pins(f'D1+:{dp} D1-:{dm} GND:GND'),sot+'Texas_DRT-3',locked+'TPD2EUSB30.pdf')
link=pins('GND:GND DM:DOCK_DM DP:DOCK_DP 5V:DOCK_5V')
def tail(s):
    s.part('W1','Four-wire USB tail','Harness',link,local+'Dock-twisted-pair-tail-v4')

strip=Sheet('LAB-dock-contact-strip-v4','Four spring contacts and hand-soldered tail')
for number,_,net in link:
    strip.part('J'+number,'S1791-42R','Spring',[('1','CONTACT',net)],local+'Harwin-S1791-42R-upright-v4',v1+'Harwin-S1791-42R-drawing-v1.pdf')
tail(strip)
strip.save()

base=Sheet('LAB-dock-usb-entry-v4','Dock USB-C input, current detection and spring harness')
usb={'1':'GND','4':'PORT_VBUS','5':'CC','6':'DOCK_DP','7':'DOCK_DM','8':None,'9':'PORT_VBUS','12':'GND'}
contact=[(side+i,(('CC1' if side=='A' else 'CC2') if i=='5' else ('SBU' if i=='8' else net)),(('CC1' if side=='A' else 'CC2') if i=='5' else net)) for side in ('A','B') for i,net in usb.items()]+[('SH','SH','GND')]
base.part('J1','USB4110-GF-A','USB4110',contact,local+'USB4110-v5',locked+'USB4110-GF-A.pdf')
base.part('U1','TUSB320LAIRWBR','CCsink',pins('CC1:CC1 CC2:CC2 PORT:GND VDET:CC_VDET ADDR:- OUT3:- OUT1:HIGH_N OUT2:- ID:- GND:GND EN_N:GND VDD:DOCK_3V3'),qfn+'Texas_X2QFN-12_1.6x1.6mm_P0.4mm',locked+'TUSB320LAI.pdf')
ldo(base,'U2','PORT_VBUS','DOCK_3V3')
base.part('U3','MAX4995CAVB+T','Limiter',pins('IN:PORT_VBUS FLAG:- ON:DOCK_3V3 GND:GND SETI:SET_I NC:- OUT:DOCK_5V OUT:DOCK_5V NC:- IN:PORT_VBUS'),qfn+'UQFN-10_1.4x1.8mm_P0.4mm',new+'ADI-MAX4995C-r4.pdf')
inv(base,'U4','HIGH_N','HIGH_EN','DOCK_3V3')
mos(base,'Q1','HIGH_EN','SET_HIGH')
esd(base,'D1','DOCK_DP','DOCK_DM')
tail(base)
for row in [('R1','1.80M','PORT_VBUS','CC_VDET'),('R2','1.80M','PORT_VBUS','CC_VDET'),('R3','10k','DOCK_3V3','HIGH_N'),('R4','453k','SET_I','GND'),('R5','75.0k','SET_I','SET_HIGH'),('R6','100k','HIGH_EN','GND'),('C1','1u','PORT_VBUS','GND'),('C2','1u','DOCK_3V3','GND'),('C3','1u','DOCK_5V','GND'),('C4','100n','DOCK_3V3','GND'),('C5','100n','DOCK_3V3','GND')]:
    base.passive(*row)
base.save()

host=Sheet('LAB-pocket-dock-interface-v4','Pocket USB data selection, power priority and charger mode')
host.part('J951','Gold landing pads','Lands',link,local+'Pocket-dock-lands-v4')
host.part('U951','TS3USB221ARSER','USBswitch',pins('1D+:DOCK_DP 1D-:DOCK_DM 2D+:NATIVE_DP 2D-:NATIVE_DM GND:GND OE_N:GND D-:USB_D_N D+:USB_D_P S:NATIVE_SEL VCC:CTL_3V3'),qfn+'Texas_UQFN-10_1.5x2mm_P0.5mm',new+'TI-TS3USB221A-r4.pdf')
host.part('U952','TPS2116DRLR','PowerMux',pins('GND:GND OUT:CHARGE_IN IN1:VBUS PR1:PRI_LEVEL MODE:VBUS IN2:DOCK_5V OUT:CHARGE_IN ST:NATIVE_SEL'),sot+'SOT-583-8',v1+'TI-TPS2116-v1.pdf')
ldo(host,'U953','CHARGE_IN','CTL_3V3')
esd(host,'D951','DOCK_DP','DOCK_DM')
inv(host,'U954','NATIVE_SEL','CHG_EN1','CTL_3V3')
inv(host,'U955','SUSPEND_N','DOCK_SUSPEND','CTL_3V3')
host.part('U956','SN74LVC1G3157DBVR','ChgModeSwitch',pins('B2:USB_HIGH_CURRENT GND:GND B1:DOCK_SUSPEND A:CHG_EN2 VCC:CTL_3V3 S:NATIVE_SEL'),sot+'SOT-23-6',new+'TI-SN74LVC1G3157-v4.pdf')
mos(host,'Q951','RP_SUSPEND','SUSPEND_N')
mos(host,'Q952','NATIVE_SEL','RP_NATIVE_N')
mos(host,'Q953','DOCK_5V','RP_DOCK_N')
for row in [('R951','324k','VBUS','PRI_LEVEL'),('R952','100k','PRI_LEVEL','GND'),('R953','10k','CTL_3V3','NATIVE_SEL'),('R954','100k','RP_SUSPEND','GND'),('R955','10k','CTL_3V3','SUSPEND_N'),('R956','47k','3V3','RP_NATIVE_N'),('R957','47k','3V3','RP_DOCK_N'),('R958','100k','DOCK_5V','GND'),('C951','100n','CTL_3V3','GND'),('C952','1u','CHARGE_IN','GND'),('C953','1u','CTL_3V3','GND'),('C954','100n','CTL_3V3','GND'),('C955','100n','CTL_3V3','GND'),('C956','100n','CTL_3V3','GND'),('C957','100n','DOCK_5V','GND')]:
    host.passive(*row)
host.save()
(ecad/'LABDock.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(symbols.values())+')\n')
(ecad/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "LABDock") (type "KiCad") (uri "${KIPRJMOD}/LABDock.kicad_sym") (options "") (descr "V4 desk dock")))\n')
