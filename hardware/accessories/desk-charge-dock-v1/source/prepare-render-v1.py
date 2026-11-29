"""Export the released PCB skin and offsets of shared component bodies, in mm."""
import csv
from pathlib import Path
import subprocess
import sys
import pcbnew as k

study = Path(__file__).resolve().parents[1]
revisions = study.parents[1] / "rev-4"
release = next((revisions / "locked-40-r1/40").glob("*.kicad_pcb"))
old = next((revisions / "battery-cartridge-r4/electrical/40").glob("*.kicad_pcb"))
output = Path(sys.argv[1])
output.mkdir(parents=True, exist_ok=True)
subprocess.run(["kicad-cli", "pcb", "export", "glb", "--no-components", "--include-pads",
                "--include-silkscreen", "--include-soldermask", "-o", str(output / "locked-board.glb"),
                str(release)], check=True)
def centers(path):
    return {f.GetReference(): tuple(k.ToMM(v) for v in f.GetPosition())
            for f in k.LoadBoard(str(path)).GetFootprints()}
before, after = centers(old), centers(release)
with (output / "shifts.csv").open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(["ref","dx","dy"])
    for ref in sorted(before.keys() & after.keys()):
        writer.writerow([ref, round(after[ref][0]-before[ref][0], 5),
                         round(after[ref][1]-before[ref][1], 5)])
