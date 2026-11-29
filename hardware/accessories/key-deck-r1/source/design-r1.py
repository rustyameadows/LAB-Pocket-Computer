"""Schematic, pin map and placement for LAB Key Deck. Coordinates are native Pocket millimetres."""
from pathlib import Path
from uuid import uuid5,NAMESPACE_DNS
from dataclasses import dataclass
import json
root=Path(__file__).resolve().parents[1]
ec=root/'electrical'
name='LAB-Key-Deck-r1'
def uid(key):return str(uuid5(NAMESPACE_DNS,'lab-key-deck-r1/'+key))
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
lib='Deck-r1:'
def add(ref,kind,v,fp,ns,xy,back,angle,sheet,doc,opt=False):
 assert set(ns)=={i for i,_,_ in types[kind]},(ref,ns)
 parts.append(Part(ref,kind,v,fp,ns,xy,back,angle,sheet,doc,opt))
def passive(ref,kind,v,fp,a,b,xy,back=True,angle=0,sheet='power',doc='',opt=False):
 add(ref,kind,v,fp,{'1':a,'2':b},xy,back,angle,sheet,doc,opt)
rf='Resistor_SMD:R_0603_1608Metric'
cf='Capacitor_SMD:C_0603_1608Metric'
def resistor(ref,v,a,b,xy,angle=0):
 passive(ref,'R',v,rf,a,b,xy,angle=angle,doc='Yageo-RC0603-family.pdf')
def cap(ref,rail,xy,sheet,opt=False,one=False):
 passive(ref,'C','1u' if one else '100n',cf,rail,'GND',xy,sheet=sheet,doc='C0603C105K8PACTU.pdf' if one else 'C0603C104K5RACTU.pdf',opt=opt)
module={f'D{i}':f'ROW{i+1}' for i in range(4)}
module.update({f'D{i+4}':f'COL{i+1}' for i in range(5)})
module.update({'D9':'PIX_MCU','D10':'DOCK_SENSE','5V':'SYS5','G':'GND','3V':None})
add('A1','QTPy','Adafruit 4900',lib+'QT-Py-4900-r1',module,(101,38.6),True,0,'power','QT-Py-RP2040-guide-r1.pdf')
add('J1','Dock','V3 dock power lands',lib+'LAB-Dock-front-lands-v3',{'1':'GND','2':'DOCK_5V'},(101,192),False,0,'power','')
passive('D30','Diode','SS14-13-F','Diode_SMD:D_SMA','SYS5','DOCK_5V',(114.5,166.0),doc='SS14-r1.pdf')
resistor('R1','100k','PIX_MCU','GND',(70.5,116))
resistor('R2','100R','PIX_5V','PIX_START',(73.7,118.6))
resistor('R3','2.2k','DOCK_5V','DOCK_SENSE',(111,151))
resistor('R4','2.7k','DOCK_SENSE','GND',(115,151))
add('U1','Buffer','SN74LV1T34DBVR','Package_TO_SOT_SMD:SOT-23-5',dict(zip(['1','2','3','4','5'],[None,'PIX_MCU','GND','PIX_5V','SYS5'])),(74.2,114.4),True,0,'power','SN74LV1T34-r1.pdf')
cap('C30','SYS5',(78,114.5),'power')
cap('C31','SYS5',(112.6,46.5),'power',one=True)
for i,(x,y) in enumerate([(84.5,36.5),(134,36.5),(69.5,98)],41):
 add('H'+str(i),'Post','9774020633R',lib+'Wurth-9774020633R-NPTH-clearance',{'1':None},(x,y),False,0,'power','Wurth-9774020633R-r1.pdf',True)
# Signals leave the first row on its right end and alternate direction on successive rows.
chain=[1,2,3,4,5,10,9,8,7,6,11,12,13,14,15,20,19,18,17,16]
rear=[(64.5,175.5),(64.5,100.5),(64.5,50.5),(137.5,50.5),(137.5,100.5),(137.5,175.5)]
for n in range(1,21):
 r,c=divmod(n-1,5);x,y=74+13.5*c,125.4+17*r
 sk=f'K{n:02d}';sref='SW'+str(n);lref='L'+str(n)
 passive(sref,'Key','TL3301NF160QG',lib+'TL3301-key-v5',sk,f'COL{c+1}',(x,y),False,90,'keys','TL3301NF160QG.pdf')
 passive('D'+str(n),'Diode','BAS316,115','Diode_SMD:D_SOD-323',f'ROW{r+1}',sk,(x,y+1.5),True,0,'keys','BAS316.pdf')
 pos=chain.index(n)
 add(lref,'MicroRGB','SK6805-EC10-000',lib+'SK6805-EC10-v5',
     {'1':'GND','2':'PIX_START' if pos==0 else f'PIX{pos:02d}','3':'SYS5','4':f'PIX{pos+1:02d}'},(x,round(y-4.17,2)),False,0,'pixels','SK6805-EC10-000.pdf')
 cap('C'+str(n),'SYS5',(x,y-5.15),'pixels')
for i,(x,y) in enumerate(rear):
 add('L'+str(21+i),'EdgeRGB','WS2812B-V6',lib+'WS2812B-V6',
     {'1':'SYS5','2':f'PIX{21+i:02d}' if i<5 else None,'3':'GND','4':f'PIX{20+i:02d}'},(x,y),True,90,'edges','WS2812B-V6-EN-r1.pdf',True)
 cap('C'+str(21+i),'SYS5',(x+(5 if x<101 else -5),y),'edges',True)
