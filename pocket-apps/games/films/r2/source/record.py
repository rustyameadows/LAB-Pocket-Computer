"""Sample an unmodified r3 MicroPython device kit at 30 Hz with real key edges."""
import sys,json,game
from pocket import Player,KEYS
kind,package,plans_file,folder=sys.argv[1:5]
class Board:
    size=720
    revision=0
    colors=()
    def present_native_rgb565(self,frame,w,h):
        assert (w,h)==(720,720)
        self.revision+=1
    def write_board_leds(self,colors):
        self.colors=colors
board=Board()
player=Player(board,package)
keys={n:1<<(k-1) for k,n in KEYS}
with open(plans_file) as stream:plans=json.load(stream)
frames=[];events=[];seen_lcd=-1;visible=True
def tick(mask=0):
    global seen_lcd
    player.step(mask)
    if not visible:return
    if board.revision!=seen_lcd:
        with open(folder+'/'+str(board.revision)+'.565','wb') as out:out.write(player.pixels)
        seen_lcd=board.revision
    assert len(board.colors)==32
    frames.append([str(board.revision),board.colors])
    waves=game.state['ripples']
    if waves and waves[-1][1]==1:events.append([len(frames)-1,'finish' if waves[-1][2] else 'pickup',waves[-1][0]])
def hold(count):
    for _ in range(count):tick()
def tap(key,count=1):
    tick(keys[key]);hold(count-1)
hold(36)
if kind=='poppy-post':
    tap('a',26);tap('a',16)
    for n,plan in enumerate(plans[:4]):
        visible=n in (0,3)
        if n:
            if visible:events.append([len(frames),'cut',n])
            tap('a',14)
        for action in plan:tap(action,25 if n==0 else 19)
        assert game.state['mode']=='delivered'
        hold(31 if n==0 else 34)
else:
    tap('a',15)
    for n,plan in enumerate(plans):
        if n:
            visible=False
            tap('a',4)
        for i,d in enumerate(plan):
            if n==2 and i==22:
                visible=True
                events.append([len(frames),'cut',n])
            tap(game.KEYS[d],game.PACES[n])
        assert game.state['mode'] in ('home','finish')
        hold(22 if n==0 else 48)
with open(folder+'/frames.json','w') as out:json.dump(frames,out)
with open(folder+'/events.json','w') as out:json.dump(events,out)
print(kind,len(frames),'frames',events)
player.close()
