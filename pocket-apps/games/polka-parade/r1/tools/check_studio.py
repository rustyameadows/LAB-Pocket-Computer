"""Check the saved game's rules and rendering within the LAB engine budget."""
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from engine import Game
root=Path(__file__).resolve().parents[1]
g=Game((root/'cache/cartridge.py').read_text())
plans=json.loads((root/'cache/solutions.json').read_text())
dirs=['right','down','left','up']
def stats():
    result=g.inspect()
    assert not result['error'],result['error']
    return result['metrics']
g.step(['a']);g.step([])
for n,plan in enumerate(plans):
    for d in plan:
        g.step([dirs[d]])
        for _ in range([13,12,11][n]-1):g.step([])
        assert stats()['mode']!='crash'
    assert stats()['mode'] in ('home','finish')
    if n<2:g.step(['a']);g.step([])
result=stats()
assert result['mode']=='finish' and result['score']==15
print('All gardens completed in LAB Studio; 15 hatchlings and no runtime errors.')
