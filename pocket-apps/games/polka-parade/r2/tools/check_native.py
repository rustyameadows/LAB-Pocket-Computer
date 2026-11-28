"""Run in Unix MicroPython with the extracted game directory on MICROPYPATH."""
import game,json,sys
from pocket import Player,KEYS
side=int(sys.argv[1]);folder=sys.argv[2];out=sys.argv[3]
class Board:
    size=side
    def present_native_rgb565(self,p,w,h):
        assert w==side and h==side and len(p)==side*side*2
p=Player(Board(),folder);masks={v:1<<(k-1) for k,v in KEYS}
def capture(name):
    with open(out+'/'+name+'-'+str(side)+'.rgb','wb') as f:f.write(p.pixels)
p.step(0);capture('cover')
p.step(masks['a']);p.step(0)
with open(sys.argv[4]) as f:plans=json.load(f)
movie=open(out+'/parade-480.rgb','wb') if side==480 else None
for level,plan in enumerate(plans):
    assert game.state['mode']=='ready' and game.state['level']==level
    for i,d in enumerate(plan):
        for t in range(game.PACES[level]):
            p.step(masks[game.KEYS[d]] if t==0 else 0)
            if movie and level==0 and (i*game.PACES[level]+t)%2==0:movie.write(p.pixels)
            if level==0 and i==12 and t==4:capture('play')
        assert game.state['mode']!='crash'
    assert game.state['mode'] in ('home','finish')
    if level<2:p.step(masks['a']);p.step(0)
if movie:movie.close()
assert game.state['score']==15
print(side,'square framebuffer: all 15 hatchlings home')
p.close()
