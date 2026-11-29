"""Schematic, pin map and placement for LAB Key Deck. Coordinates are native Pocket millimetres."""
from pathlib import Path
from uuid import uuid5,NAMESPACE_DNS
from dataclasses import dataclass
import json
root=Path(__file__).resolve().parents[1]
ec=root/'electrical'
name='LAB-Key-Deck-r2'
def uid(key):return str(uuid5(NAMESPACE_DNS,'lab-key-deck-r2/'+key))
# Pins are in drawing order. Module numbers name the breakout silk, independent of MCU package pins.
types={
 'Key': [('1','1','passive'),('2','2','passive')],
 'Diode': [('1','K','passive'),('2','A','passive')],
 'R': [('1','1','passive'),('2','2','passive')],
 'C': [('1','1','passive'),('2','2','passive')],
 'MicroRGB': [('2','DI','input'),('3','VDD','power_in'),('4','DO','output'),('1','GND','power_in')],
 'EdgeRGB': [('4','DI','input'),('1','VDD','power_in'),('2','DO','output'),('3','GND','power_in')],
 'QTPy': [(f'D{i}',f'D{i}','bidirectional') for i in range(7)]+[('5V','5V','power_out'),('G','GND','power_out'),('3V','3V3','power_out')]+[(f'D{i}',f'D{i}','bidirectional') for i in (10,9,8,7)],
 'Buffer':[('1','NC','no_connect'),('2','A','input'),('3','GND','power_in'),('4','Y','output'),('5','VCC','power_in')],
 'Dock':[('1','GND','passive'),('2','5 V','passive')], 'Post':[('1','Body','passive')]
}
@dataclass
class Part:
 ref:str; kind:str; value:str; fp:str; nets:dict; xy:tuple; back:bool; angle:int; sheet:str; doc:str; optional:bool=False
parts=[]
lib='Deck-r2:'
def add(ref,kind,v,fp,ns,xy,back,angle,sheet,doc,opt=False):
 assert set(ns)=={i for i,_,_ in types[kind]},(ref,ns)
 parts.append(Part(ref,kind,v,fp,ns,xy,back,angle,sheet,doc,opt))
def passive(ref,kind,v,fp,a,b,xy,back=True,angle=0,sheet='power',doc='',opt=False):
 add(ref,kind,v,fp,{'1':a,'2':b},xy,back,angle,sheet,doc,opt)
rf='Resistor_SMD:R_0603_1608Metric'
cf='Capacitor_SMD:C_0603_1608Metric'
def resistor(ref,v,a,b,xy,angle=0):
 passive(ref,'R',v,rf,a,b,xy,angle=angle,doc='R-0603-r2.pdf')
def cap(ref,rail,xy,sheet,opt=False,one=False):
 passive(ref,'C','1u' if one else '100n',cf,rail,'GND',xy,sheet=sheet,doc='C-0603-1u-r2.pdf' if one else 'C-0603-100n-r2.pdf',opt=opt)
# Signals leave the first row on its right end and alternate direction on successive rows.
chain=[1,2,3,4,5,10,9,8,7,6,11,12,13,14,15,20,19,18,17,16]
rear=[(64.5,175.5),(64.5,100.5),(64.5,50.5),(137.5,50.5),(137.5,100.5),(137.5,175.5)]
for n in range(1,21):
 r,c=divmod(n-1,5);x,y=74+13.5*c,125.4+17*r
 support_x=82 if c==2 and r>=2 else x
 sk=f'K{n:02d}';sref='SW'+str(n);lref='L'+str(n)
 passive(sref,'Key','TL3301NF160QG',lib+'TL3301-key-v5',sk,f'COL{c+1}',(x,y),False,90,'keys','TL3301NF160QG.pdf')
 passive('D'+str(n),'Diode','BAS316,115','Diode_SMD:D_SOD-323',f'ROW{r+1}',sk,(support_x,y+1.5),True,0,'keys','BAS316.pdf')
 pos=chain.index(n)
 add(lref,'MicroRGB','SK6805-EC10-000',lib+'SK6805-EC10-v5',
     {'1':'GND','2':'PIX_START' if pos==0 else f'PIX{pos:02d}','3':'SYS5','4':f'PIX{pos+1:02d}'},(x,round(y-4.17,2)),False,0,'pixels','SK6805-EC10-000.pdf')
 cap('C'+str(n),'SYS5',(support_x,y-5.15),'pixels')
for i,(x,y) in enumerate(rear):
 add('L'+str(21+i),'EdgeRGB','WS2812B-V6',lib+'WS2812B-V6',
     {'1':'SYS5','2':f'PIX{21+i:02d}' if i<5 else None,'3':'GND','4':f'PIX{20+i:02d}'},(x,y),True,90,'edges','WS2812B-V6-EN-r1.pdf',True)
 cap('C'+str(21+i),'SYS5',(x+(5 if x<101 else -5),y),'edges',True)

# A direct copy of the Pocket's rear-mounted bottom-entry USB-C connector.
types.pop('QTPy')
usb_pins=('A1','A4','A5','A6','A7','A8','A9','A12','B1','B4','B5','B6','B7','B8','B9','B12','SH')
usb_nets=('GND','VBUS','CC1','USB_DP','USB_DM',None,'VBUS','GND','GND','VBUS','CC2','USB_DP','USB_DM',None,'VBUS','GND','GND')
types['USB']=[(n,n,'power_out' if n in ('A1','A4') else 'passive') for n in usb_pins]
add('J1','USB','USB4110-GF-A',lib+'USB4110-v5',dict(zip(usb_pins,usb_nets)),(101,188.325),True,0,'power','USB4110-GF-A.pdf')
add('J2','Dock','Dock power lands',lib+'LAB-Dock-front-lands-v3',{'1':'GND','2':'DOCK_5V'},(101,192),False,0,'power','')
types['Rectifier']=[('1','K','power_out'),('2','A','passive')]
passive('D30','Rectifier','SS14','Diode_SMD:D_SMA','SYS5','DOCK_5V',(121,171.8),doc='SS14-dock-r2.pdf')
passive('D31','Diode','SS14','Diode_SMD:D_SMA','SYS5','VBUS',(111,175),doc='SS14-dock-r2.pdf')
resistor('R1','100k','PIX_MCU','GND',(70.5,116))
resistor('R2','100R','PIX_5V','PIX_START',(73.7,118.6))
resistor('R3','2.2k','DOCK_5V','DOCK_SENSE',(114,147))
resistor('R4','2.7k','DOCK_SENSE','GND',(118,147))
resistor('R5','5.1k','CC1','GND',(107,181.7));resistor('R6','5.1k','CC2','GND',(89.5,168.0))
add('U1','Buffer','SN74LV1T34DBVR','Package_TO_SOT_SMD:SOT-23-5',dict(zip(['1','2','3','4','5'],[None,'PIX_MCU','GND','PIX_5V','SYS5'])),(74.2,114.4),True,0,'power','SN74LV1T34-r1.pdf')
cap('C30','SYS5',(78,114.5),'power')
types['LDO']=[('1','VIN','power_in'),('2','GND','power_in'),('3','EN','input'),('4','NC','no_connect'),('5','OUT','power_out')]
add('U4','LDO','AP2112K-3.3TRG1','Package_TO_SOT_SMD:SOT-23-5',dict(zip('12345',['SYS5','GND','SYS5',None,'V3V3'])),(115,165),True,0,'power','AP2112K-r2.pdf')
for n,xy,v in [(31,(119,164.2),'SYS5'),(32,(115,168.1),'V3V3')]:
 cap('C'+str(n),v,xy,'power',one=True)
types['ESD']=[('1','D1','passive'),('2','D2','passive'),('3','GND','passive')]
add('D32','ESD','TPD2EUSB30DRTR','Package_TO_SOT_SMD:Texas_DRT-3',dict(zip('123',['USB_DP','USB_DM','GND'])),(100.65,182.75),True,180,'power','TPD2EUSB30.pdf')
passive('SW21','Key','TL3301NF160QG',lib+'TL3301-key-v5','USB_BOOT','GND',(124,112),angle=90,sheet='core',doc='TL3301NF160QG.pdf')
def transform(xy):return (round(xy[0]+1,5),round(263.4-xy[1],5))
reference=json.loads((root/'source/pi-core-r2.json').read_text())
core_map={}
def signal(net):
 shared={'+3V3':'V3V3','+1V1':'CORE_1V1','GND':'GND','Net-(U3-USB_DP)':'MCU_DP','Net-(U3-USB_DM)':'MCU_DM','Net-(C3-Pad1)':'XTAL_LOAD','/USB_D+':'USB_DP','/USB_D-':'USB_DM','/~{USB_BOOT}':'USB_BOOT'}
 if net in shared:return shared[net]
 if net.startswith('/GPIO'):
  pin=int(net[5:].split('_')[0])
  return (['ROW1','ROW2','ROW3','ROW4','COL1','COL2','COL3','COL4','COL5','PIX_MCU','DOCK_SENSE']+[None]*19)[pin]
 if net in ('/RUN','/SWCLK','/SWD'):return None
 return net.lstrip('/')
for orig in ['U3','U2','X1','R1','R2','R3','R4','R5']+['C'+str(i) for i in range(2,17) if i!=4]:
 rec=reference[orig];pads=rec['pads'];nets={p:signal(v[0]) for p,v in pads.items()};xy=transform(rec['xy'])
 ref=orig if not orig.startswith(('C','R')) else orig[0]+str(40+int(orig[1:]))
 core_map[ref]=rec
 if orig in ('U3','U2','X1'):
  kind,mpn,fp,doc={
    'U3':('MCU','RP2040','Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm','RP2040-r2.pdf'),
    'U2':('Flash','W25Q128JVSIQ','Package_SO:SOIC-8_5.3x5.3mm_P1.27mm','W25Q128JV.pdf'),
    'X1':('Crystal','ABM8-272-T3','Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm','ABM8-272-T3.pdf')}[orig]
  types[kind]=[(p,pads[p][1],pads[p][2].split('+')[0]) for p in sorted(pads,key=int)]
  add(ref,kind,mpn,fp,nets,xy,True,0,'core',doc)
 else:
  kind=orig[0];v=rec['value']
  fp='Capacitor_SMD:C_0402_1005Metric' if kind=='C' else 'Resistor_SMD:R_0402_1005Metric'
  passive(ref,kind,v,fp,nets['1'],nets['2'],xy,sheet='bypass' if kind=='C' else 'core',doc=f'{kind}-0402-{v}-r2.pdf')
# Put the MCU first in its sheet so that the pin table has its own drawing space.
parts.sort(key=lambda p: 0 if p.kind=='MCU' else 1)
for ref,xy in zip(('H41','H42','H43'),((84.5,36.5),(134,36.5),(69.5,98))):
 add(ref,'Post','Carrier mounting land',lib+'Carrier-land-r2',{'1':None},xy,False,0,'power','')
