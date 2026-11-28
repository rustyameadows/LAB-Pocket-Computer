from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,subprocess
root=Path(__file__).resolve().parents[1]
def build(job):
    kind,part=job
    target=root/'mechanical'/f'{kind}-{part}-v2.stl'
    run=subprocess.run([os.environ.get('OPENSCAD','openscad'),'--export-format','binstl',
                        '-o',str(target),'-D',f'kind="{kind}"','-D',f'part="{part}"',
                        str(root/'source/pack-v2.scad')],capture_output=True,text=True)
    if run.returncode or 'ERROR:' in run.stderr: raise RuntimeError(run.stderr)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(build,[(k,p) for k in ('jauch','adafruit','slim') for p in ('tray','lid','dummy')]))
