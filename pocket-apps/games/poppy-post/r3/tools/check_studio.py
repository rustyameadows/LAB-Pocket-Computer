"""Play the six shortest routes through the Studio game loop and its compute budget."""
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from engine import Game
root=Path(__file__).resolve().parents[1]
cache=root/'cache'
g=Game((cache/'cartridge.py').read_text())
def state():return g.inspect()['metrics']
def key(k):g.step([k]);g.step([])
def move(k):
    g.step([k])
    for i in range(8):g.step([])
key('a');key('a')
key('b')
move('right')
assert state()['letters']==1
key('b')
assert state()['letters']==0 and state()['moves']==0
move('right')
key('start');assert state()['mode']=='pause'
key('b');assert state()['moves']==0
for n,route in enumerate(json.loads((cache/'solutions.json').read_text())):
    assert state()['route']==n
    for action in route:move(action)
    assert state()['mode']=='delivered' and state()['moves']==len(route)
    key('a')
assert state()['mode']=='finished' and state()['perfect']==6
print('Studio completed all six routes, optimal ratings, undo and restart;',state()['score'],'letters.')
