"""Run in MicroPython against an extracted release on MICROPYPATH."""
import sys
from pocket import r4_key_leds,Player
class Bus:
    def __init__(self):
        self.p=[(1,2,3)]*32
        self.calls=0
    def __len__(self):return len(self.p)
    def __setitem__(self,i,c):self.p[i]=c
    def write(self):self.calls+=1
class Board:
    size=480
    def present_native_rgb565(self,p,w,h):pass
pixels=Bus()
player=Player(Board(),sys.argv[1],r4_key_leds(pixels))
player.step(0);colors=pixels.p[12:]
assert len(set(colors))>1 and pixels.calls==1
player.step(0);assert pixels.calls==1
player.close();assert pixels.p[:12]==[(1,2,3)]*12 and pixels.p[12:]==[(0,0,0)]*20
print('R4 LED13–32, idle deduplication and clean exit verified')
