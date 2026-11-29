"""Check the four finished shell STLs against the three R7 bases, cells and dressed harnesses."""
import json, runpy, sys
from pathlib import Path
import manifold3d as md
r7,r8=map(Path,sys.argv[1:])
g=runpy.run_path(str(r7/'source/geometry-r7.py'))
report={}
for kind in g['cells']:
    core=[g['load'](r7/'mechanical'/f'{kind}-base-r7.stl'),g['cellbody'](kind),g['terminal']()]
    core.extend(g['load'](p) for p in sorted((r7/'review/assembly-parts-r7').glob(f'{kind}-*.stl')))
    loaded=md.Manifold.batch_boolean(core,md.OpType.Add)
    size='slim' if kind=='batteryspace' else 'standard'
    for style in ('hills','dunes'):
        shell=g['load'](r8/f'mechanical/LAB-40-{size}-{style}-shell-r8.stl')
        volume=max(abs((shell.translate((0,0,z))^loaded).volume()) for z in (0,.15,.50,1,2,4,8,16))
        assert volume<.005,(kind,style,volume)
        report[kind+'-'+style]={'max_shell_overlap_during_removal_mm3':round(volume,6)}
(r8/'validation/loaded-fit-r8.json').write_text(json.dumps(report,indent=2)+'\n')
