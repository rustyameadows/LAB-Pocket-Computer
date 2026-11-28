"""Measure assembled volumetric interference between exported shell halves and the maximum cell."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import subprocess, struct, os, json
import numpy as np

root = Path(__file__).resolve().parents[1]
pairs = [('tray','lid'),('tray','dummy'),('lid','dummy')]

def overlap(kind, pair):
    paths = [root/'mechanical'/f'{kind}-{part}-v3.stl' for part in pair]
    with TemporaryDirectory() as tmp:
        script = Path(tmp)/'check.scad'
        product = Path(tmp)/'intersection.stl'
        script.write_text('intersection(){' + ''.join('import('+json.dumps(str(p))+');' for p in paths) + '}')
        result = subprocess.run([os.environ.get('OPENSCAD','openscad'),'--export-format','binstl','-o',
                                 str(product),str(script)], capture_output=True,text=True)
        if 'Current top level object is empty' in result.stderr:
            return 0.0
        if result.returncode or not product.exists():
            raise RuntimeError(result.stderr)
        blob = product.read_bytes()
        count = struct.unpack_from('<I',blob,80)[0]
        assert len(blob)==84+50*count
        tris = np.array([struct.unpack_from('<9f',blob,96+i*50) for i in range(count)]).reshape(-1,3,3)
        volume = abs(np.einsum('ij,ij->', tris[:,0],np.cross(tris[:,1],tris[:,2])) / 6)
        return round(float(volume),6)

jobs = [(kind,pair) for kind in ('jauch','adafruit','slim') for pair in pairs]
with ThreadPoolExecutor(max_workers=3) as pool:
    result = list(pool.map(lambda job:overlap(*job), jobs))
values = {kind+'_'+pair[0]+'_'+pair[1]:value for (kind,pair),value in zip(jobs,result)}
print(values)
(root/'validation/case-mating-v3.json').write_text(json.dumps({'overlap_mm3':values},indent=2)+'\n')
assert max(values.values()) < .002
