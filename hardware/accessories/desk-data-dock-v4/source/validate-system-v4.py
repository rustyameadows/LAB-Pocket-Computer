"""Verify the assembled interconnect from fresh KiCad netlists and actual copper."""
from pathlib import Path
from tempfile import TemporaryDirectory
import itertools,json,subprocess,xml.etree.ElementTree as ET
import pcbnew as k

root=Path(__file__).resolve().parents[1]
locked=root.parents[1]/'rev-4/locked-40-r1/40'
electrical=root/'electrical'
def export(path,scratch):
    file=scratch/(path.stem+'.xml')
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(file),str(path)],check=True)
    doc=ET.parse(file)
    pins={(p.get('ref'),p.get('pin')):net.get('name') for net in doc.findall('./nets/net') for p in net.findall('node')}
    parts={c.get('ref'):c.findtext('value') for c in doc.findall('./components/comp')}
    return pins,parts
def assert_board(sch,pins):
    board=k.LoadBoard(str(sch.with_suffix('.kicad_pcb')))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber():
                assert pins[fp.GetReference(),pad.GetNumber()]==pad.GetNetname(),(fp.GetReference(),pad.GetNumber())
    assert k.ToMM(board.GetDesignSettings().GetBoardThickness())==1.0 and board.GetCopperLayerCount()==4
def named(pins,ref,pin,net):
    assert pins[ref,str(pin)]==net,(ref,pin,net,pins.get((ref,str(pin))))
def ohms(value):
    return float(value.removesuffix('k'))*(1000 if value.endswith('k') else 1)
with TemporaryDirectory() as tmp:
    scratch=Path(tmp)
    strip_path=electrical/'LAB-dock-contact-strip-v4.kicad_sch'
    entry_path=electrical/'LAB-dock-usb-entry-v4.kicad_sch'
    strip,_=export(strip_path,scratch)
    base,bparts=export(entry_path,scratch)
    old,oparts=export(locked/'LAB-40-locked-r1.kicad_sch',scratch)
    host,hparts=export(root/'pocket/LAB-40-data-dock-v4.kicad_sch',scratch)
    assert_board(strip_path,strip);assert_board(entry_path,base)
    expected={('U11','6'):'CHG_EN1',('U11','5'):'CHG_EN2',('U2','20'):'RP_SUSPEND',('U2','21'):'RP_NATIVE_N',('U2','22'):'RP_DOCK_N'}
    expected.update({(ref,pin):'CHARGE_IN' for ref,pin in [('C18','1'),('C41','1'),('R34','1'),('U11','13'),('U12','5')]})
    for letter,n in [('P','6'),('M','7')]:
        expected['D22','1' if letter=='P' else '2']='NATIVE_D'+letter
        for side in ('A','B'):expected['J1',side+n]='NATIVE_D'+letter
    diff={p:host.get(p) for p in old if host.get(p)!=old[p]}
    assert diff==expected and all(hparts[r]==v for r,v in oparts.items())
    for index,net in enumerate(('GND','DOCK_DM','DOCK_DP','DOCK_5V'),1):
        named(strip,'J'+str(index),1,net);named(strip,'W1',index,net)
        named(base,'W1',index,net);named(host,'J951',index,net)
    for net,usbp,dpin,mux_in,mux_native,mux_out,s31_pin in [('DOCK_DM','7',2,2,4,7,45),('DOCK_DP','6',1,1,3,8,44)]:
        for side in ('A','B'):
            named(base,'J1',side+usbp,net)
            named(host,'J1',side+usbp,host['U951',str(mux_native)])
        named(base,'D1',dpin,net);named(host,'D951',dpin,net)
        named(host,'U951',mux_in,net);named(host,'U1',s31_pin,host['U951',str(mux_out)])
    for ref,pin,net in [('U952',3,'VBUS'),('U952',5,'VBUS'),('U952',6,'DOCK_5V'),('U952',2,'CHARGE_IN'),('U952',7,'CHARGE_IN'),('U952',8,'NATIVE_SEL'),('U951',9,'NATIVE_SEL'),('U951',6,'GND'),('U956',6,'NATIVE_SEL'),('U956',4,'CHG_EN2'),('U956',3,'DOCK_SUSPEND'),('U956',1,'USB_HIGH_CURRENT'),('U954',2,'NATIVE_SEL'),('U954',4,'CHG_EN1'),('U11',1,'PACK_TS')]:named(host,ref,pin,net)
    for ref,pin,net in [('U1',7,'HIGH_N'),('U4',2,'HIGH_N'),('U4',4,'HIGH_EN'),('Q1',1,'HIGH_EN'),('Q1',3,'SET_HIGH'),('R5',2,'SET_HIGH'),('R5',1,'SET_I'),('U3',5,'SET_I'),('U3',7,'DOCK_5V'),('U3',8,'DOCK_5V'),('U3',1,'PORT_VBUS'),('U3',10,'PORT_VBUS')]:named(base,ref,pin,net)
    rlow=ohms(bparts['R4'])/1000
    raux=ohms(bparts['R5'])/1000
    targets=[round(29042/(2.48+v),2) for v in (rlow,rlow*raux/(rlow+raux))]
    cases=[]
    for native,dock,high,suspend in itertools.product((False,True),repeat=4):
        source='native' if native else 'dock' if dock else 'none'
        en1=int(not native) if source!='none' else None
        en2=int(high if native else suspend) if source!='none' else None
        mode={(None,None):'unpowered',(0,0):'USB100',(0,1):'ILIM',(1,0):'USB500 with voltage DPM',(1,1):'input suspend'}[en1,en2]
        cases.append(dict(native=native,dock=dock,active_source_high_advertisement=high,suspend_request=suspend,selected=source,charger_mode=mode))
    output={'existing_pin_changes':{'.'.join(pin):[old[pin],net] for pin,net in sorted(diff.items())},'preserved_existing_parts':len(oparts),'added_pocket_parts_including_contacts':len(hparts)-len(oparts),'four_conductors_checked_through_both_boards':True,'dock_input_current_limits_mA_typical_at_switch_output':targets,'truth_table_steady_state':cases,'validation_method':'KiCad netlists, routed pad nets, and datasheet truth tables. No hardware measurements.'}
    (root/'validation/system-v4.json').write_text(json.dumps(output,indent=2)+'\n')
    print(len(diff),'intended pin changes;',len(cases),'power cases;',targets,'mA design limits')
