"""Run inside Unix MicroPython. Capture the actual Pocket framebuffer at each selected step."""
import json, sys, game
from pocket import Player
side=int(sys.argv[1])
folder=sys.argv[2]
output=sys.argv[3]
class Board:
    size=side
    def present_native_rgb565(self,b,w,h):
        assert w==side and h==side and len(b)==side*side*2
b=Board()
p=Player(b,folder)
keys={'up':2,'left':6,'down':7,'right':8,'b':9,'a':10,'start':5}
def key(name):
    p.step(1<<(keys[name]-1));p.step(0)
def move(name):
    p.step(1<<(keys[name]-1))
    for i in range(8):p.step(0)
def capture(name):
    with open(output+'/'+name+'-'+str(side)+'.raw','wb') as f:f.write(p.pixels)
p.step(0);capture('cover')
key('a');capture('guide')
key('a');assert game.state['mode']=='play'
move('right');assert game.state['letters']==1
key('b');assert game.state['letters']==0
key('start');assert game.state['mode']=='pause'
key('a');assert game.state['mode']=='play'
with open(sys.argv[4]) as f:solutions=json.load(f)
for n,route in enumerate(solutions):
    assert game.state['route']==n
    for i,name in enumerate(route):
        if i==2 and n==3:
            p.step(1<<(keys[name]-1))
            for a in range(4):p.step(0)
            capture('flight')
            for a in range(4):p.step(0)
        else:move(name)
    assert game.state['mode']=='delivered' and game.state['moves']==len(route)
    capture('receipt')
    key('a')
assert game.state['mode']=='finished' and game.state['perfect']==6
print(side,game.state['score'],'letters, six completed deliveries, six shortest paths')
p.close()
