"""Export standalone KiCad placement boards and verify the serialized LED chain."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import zipfile

import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
MODEL = re.compile(r'\(model "\$\{KIPRJMOD\}/\.\./(libraries/[^"]+)"')


def build(host_root, code, layout, points, work):
    board = k.LoadBoard(str(host_root/code/f'LAB-Pocket-S31-{code}-r5.kicad_pcb'))
    original = board.FindFootprintByReference('LED13')
    supply, ground = (original.FindPadByNumber(i).GetNet() for i in ('3','1'))
    source = board.FindFootprintByReference('LED32')
    for index, (x,y) in enumerate(points,33):
        fp = k.FootprintLoad(str(host_root/'libraries/LAB-r1.pretty'),'SK6805-EC10-v5')
        fp.SetFPID(original.GetFPID())
        fp.SetReference(f'LED{index}')
        fp.SetAttributes(fp.GetAttributes() | k.FP_BOARD_ONLY)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetPosition(k.VECTOR2I(round(x*1e6),round(y*1e6)))
        board.Add(fp)
        wire = k.NETINFO_ITEM(board,f'FIELD_DATA_{index:03}')
        board.Add(wire)
        source.FindPadByNumber('4').SetNet(wire)
        fp.FindPadByNumber('1').SetNet(ground)
        fp.FindPadByNumber('2').SetNet(wire)
        fp.FindPadByNumber('3').SetNet(supply)
        for pad in fp.Pads():
            template = original.FindPadByNumber(pad.GetNumber())
            pad.SetPinFunction(template.GetPinFunction())
            pad.SetPinType(template.GetPinType())
        source = fp
    title=board.GetTitleBlock()
    title.SetTitle('LAB Pocket S31 / '+layout+' / LED placement study')
    title.SetRevision('LED study R2')
    title.SetComment(0,'Placement and proposed chain only. Power and routing require design.')
    board.SetTitleBlock(title)
    name=f'LAB-S31-{code}-{layout}-placement-r2.kicad_pcb'
    path = work/name
    assert k.SaveBoard(str(path),board)
    saved = k.LoadBoard(str(path))
    fp_by_ref={f.GetReference():f for f in saved.GetFootprints()}
    previous=fp_by_ref['LED32']
    data_nets=Counter(p.GetNetname() for f in saved.GetFootprints() for p in f.Pads()
                      if p.GetNetname().startswith('FIELD_DATA_'))
    assert len(data_nets)==len(points) and set(data_nets.values())=={2}
    for index,(x,y) in enumerate(points,33):
        fp=fp_by_ref[f'LED{index}']
        assert fp.GetPosition()==k.VECTOR2I(round(x*1e6),round(y*1e6))
        assert fp.FindPadByNumber('1').GetNetname()=='GND'
        assert fp.FindPadByNumber('3').GetNetname()=='LED_5V_SW'
        assert fp.FindPadByNumber('2').GetNetname()==previous.FindPadByNumber('4').GetNetname()
        previous=fp
    assert not previous.FindPadByNumber('4').GetNetname()
    return path


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('host_r5','positions','scratch','output_zip'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.scratch.mkdir(parents=True,exist_ok=True)
    placements=json.loads(args.positions.read_text())
    models=set()
    with zipfile.ZipFile(args.output_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as archive:
        for code in ('34','40'):
            for key,name in [('weave2','woven'),('stars2','star-field')]:
                path=build(args.host_r5,code,name,placements[code]['layouts'][key],args.scratch)
                models.update(MODEL.findall(path.read_text()))
                archive.write(path,'boards/'+path.name)
                # Bring the original PCB design rules along when opened as a standalone study.
                project=json.loads((args.host_r5/code/f'LAB-Pocket-S31-{code}-r5.kicad_pro').read_text())
                settings={k:project[k] for k in ('board','net_settings','meta')}
                settings['meta']['filename']=path.with_suffix('.kicad_pro').name
                archive.writestr('boards/'+settings['meta']['filename'],json.dumps(settings,indent=2))
        archive.write(args.host_r5/'40/fp-lib-table','boards/fp-lib-table')
        for library in (args.host_r5/'libraries').glob('*.pretty'):
            for footprint in sorted(library.glob('*.kicad_mod')):
                archive.write(footprint,footprint.relative_to(args.host_r5))
        assert models
        for model in sorted(models):
            archive.write(args.host_r5/model,model)
        archive.writestr('README-r2.txt',
            'Extract the full archive together. Open any .kicad_pcb in boards/ with KiCad 10.\n'
            'Each study includes the original R5 host and the R2 front LED field.\n'
            'LED33 onward follow the R2 placement JSON in serial data order.\n'
            'Board-only placement studies. Power, decoupling, routing and schematic integration are pending.\n'
            'Project STEP models are included. Standard KiCad models use the installed KiCad libraries.\n')
    print('Verified four saved boards, their new LED centres, grounds, supplies and one-to-one serial links.')
