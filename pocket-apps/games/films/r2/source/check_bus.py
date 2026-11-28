"""Exercise the modern and previous Pocket bindings, including latched rewards."""
import sys
from pocket import KEYS, Player, r4_game_leds, r4_key_leds
class Bus:
    def __init__(self):
        self.p=[(1,2,3)]*32
        self.history=[]
    def __len__(self):return len(self.p)
    def __setitem__(self,i,c):self.p[i]=c
    def write(self):self.history.append(tuple(self.p))
class Board:
    size=480
    def present_native_rgb565(self,p,w,h):pass
def run(legacy):
    pixels=Bus(); seen=[]
    if legacy:
        player=Player(Board(),sys.argv[2],write_leds=r4_key_leds(pixels))
    else:
        player=Player(Board(),sys.argv[2],write_board_leds=r4_game_leds(pixels))
    keys={k:1<<(i-1) for i,k in KEYS}
    def step(mask=0):
        old=len(pixels.history);player.step(mask)
        assert len(pixels.history)-old in (0,1)
        seen.append(tuple(pixels.p))
    def tap(name,ticks):
        step(keys[name])
        for _ in range(ticks-1):step()
    step();step();assert len(pixels.history)==1
    if sys.argv[1]=='poppy-post':
        tap('a',2);tap('a',2);tap('right',40)
    else:
        tap('a',2);tap('right',60)
    for k in range(32):
        assert any(f[k][0]>=230 and f[k][1]<25 for f in seen),k
    player.close();assert pixels.p==[(0,0,0)]*32
    return seen
assert run(True)==run(False)
print('Legacy and full-board bindings latch identical LED1–32 waves and clear both banks on exit.')
