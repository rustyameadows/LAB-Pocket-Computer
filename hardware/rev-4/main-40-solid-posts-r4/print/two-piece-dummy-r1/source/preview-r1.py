"""Render the actual STL bodies using the same print studio as the pack plate."""
from pathlib import Path
import json,runpy,sys
repo,work=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
out=Path(__file__).resolve().parent.parent
positions=[{"name":face,"file":f"LAB-40-R4-{face}-dummy-r1.stl","offset":[tx,45,0]} for face,tx in (("front",40),("rear",135))]
(work/"positions.json").write_text(json.dumps(positions))
sys.argv=["blender","--",str(out),str(work)]
runpy.run_path(str(repo/"hardware/rev-4/battery-cartridge-r4/print/pack-frame-plate-r1/preview-r1.py"))
