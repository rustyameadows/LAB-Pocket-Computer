"""Compare every Studio key with the captured native board during the opening garden."""
import json,sys,zipfile
from pathlib import Path
kind,studio,cart,take,plans=sys.argv[1:]
sys.path.insert(0,studio)
from engine import Game
with zipfile.ZipFile(cart) as f:g=Game(f.read('main.py').decode())
events=json.loads((Path(take)/'events.json').read_text())
frames=json.loads((Path(take)/'frames.json').read_text())
path=json.loads(Path(plans).read_text())[0]
inputs=[[] for i in range(36)]
def tap(button,ticks):inputs.extend([[button]]+[[] for i in range(ticks-1)])
if kind=='poppy-post':
    tap('a',26);tap('a',16)
    for btn in path:tap(btn,25)
else:
    tap('a',15)
    for d in path:tap(['right','down','left','up'][d],13)
end=next(i for i,tag,_ in events if tag=='cut')
inputs.extend([[] for i in range(end-len(inputs))])
for i,keys in enumerate(inputs):
    g.step(keys)
    state=g.inspect();assert state['error'] is None
    lamps=state['keys']
    for k,rgb in enumerate(frames[i][1],1):
        assert lamps['key%02d'%k].lower()=='#%02x%02x%02x'%tuple(rgb),(i,k,lamps)
first=next(i for i,t,o in events if t=='pickup')
# Every key is reached, and the nearest and farthest keys peak on different ticks.
arrival=[]
for k in range(20):
    arrival.append(next(i for i in range(first,first+25) if frames[i][1][k][0]>=230 and frames[i][1][k][1]<25))
assert max(arrival)-min(arrival)>=10
print(kind,end,'frames equal on all twenty keys; first ripple spread',max(arrival)-min(arrival),'ticks.')
