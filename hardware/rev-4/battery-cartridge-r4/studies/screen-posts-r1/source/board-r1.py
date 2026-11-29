"""Create a mechanical-only variant of the four-inch layout using KiCad 10."""
from pathlib import Path
import sys, json, shutil
import pcbnew as k
source, output = (Path(v).resolve() for v in sys.argv[1:])
cfg = json.loads(Path(__file__).with_name('mount-r1.json').read_text())
board = k.LoadBoard(str(source))
original_refs = {f.GetReference() for f in board.GetFootprints()}
part = 'Mounting_Wuerth_WA-SMSI-M1.6_H2mm_9774020633'
for item in cfg['posts']:
    assert item['ref'] not in original_refs
    fp = k.FootprintLoad('/usr/share/kicad/footprints/Mounting_Wuerth.pretty', part)
    fp.SetFPID(k.LIB_ID('Mounting_Wuerth', part))
    fp.SetReference(item['ref'])
    fp.SetValue('9774020633R')
    fp.SetAttributes(fp.GetAttributes() | k.FP_BOARD_ONLY)
    fp.Reference().SetVisible(False)
    board.Add(fp)
    fp.SetPosition(k.VECTOR2I(*(k.FromMM(v) for v in item['xy'])))
k.ZONE_FILLER(board).Fill(board.Zones())
k.SaveBoard(str(output), board)
shutil.copyfile(source.with_suffix('.kicad_pro'),output.with_suffix('.kicad_pro'))
