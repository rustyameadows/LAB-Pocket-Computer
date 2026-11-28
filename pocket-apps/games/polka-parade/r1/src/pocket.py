"""Native Pocket player for Polka Parade. Supply a 480/720 PocketPort with a full presenter."""
import framebuf
import gc
import json
import time
import deflate
import game

KEYS = ((2, 'up'), (6, 'left'), (7, 'down'), (8, 'right'), (9, 'b'), (10, 'a'), (5, 'start'))
KEY_COLOR = 0x07e0

class Player:
    def __init__(self, board, folder='.'):
        self.board = board
        self.size = board.size
        if self.size not in (480,720):
            raise ValueError('Select a 480 or 720 panel')
        self.pixels = bytearray(self.size*self.size*2)
        self.screen = framebuf.FrameBuffer(self.pixels,self.size,self.size,framebuf.RGB565)
        prefix = folder.rstrip('/')+'/atlas'+str(self.size)
        with open(prefix+'.json') as f:
            self.index = json.load(f)
        self.bank = open(prefix+'.bin','rb')
        self.sprites = {}
        self.backdrop = None
        self.scene_id = ''
        self.previous = None
        self.mask = 0
        self.down = 0
        game.state = {}
        game.pressed = self.pressed
        game.scene = self.scene
        game.stamp = self.stamp
        game.init()

    def pressed(self,name):
        for number,action in KEYS:
            if action == name:
                return bool(self.down & (1<<(number-1)))
        return False

    def load(self,name):
        offset,length,w,h = self.index[name]
        self.bank.seek(offset)
        data = bytearray(w*h*2)
        with deflate.DeflateIO(self.bank,deflate.ZLIB,0,False) as stream:
            if stream.readinto(data) != len(data):
                raise ValueError('Incomplete asset: '+name)
        return framebuf.FrameBuffer(data,w,h,framebuf.RGB565),w,h

    def scene(self,name):
        self.commands.append(name)

    def stamp(self,name,x,y):
        self.commands.append((name,x,y))

    def step(self,mask):
        self.down = mask & ~self.mask
        self.mask = mask
        game.update()
        self.commands = []
        game.paint()
        if self.commands == self.previous:
            return
        self.previous = self.commands
        name = self.commands[0]
        if self.scene_id != name:
            self.backdrop = None
            gc.collect()
            self.backdrop = self.load(name)[0]
            self.scene_id = name
        self.screen.blit(self.backdrop,0,0)
        for key,x,y in self.commands[1:]:
            if key not in self.sprites:
                self.sprites[key] = self.load(key)
            src,w,h = self.sprites[key]
            self.screen.blit(src,(x*self.size)//720-w//2,(y*self.size)//720-h//2,KEY_COLOR)
        self.board.present_native_rgb565(self.pixels,self.size,self.size)

    def close(self):
        self.bank.close()

def run(board,folder='.'):
    player=Player(board,folder)
    deadline=time.ticks_ms()
    try:
        while True:
            player.step(board.read_keys())
            deadline=time.ticks_add(deadline,33)
            wait=time.ticks_diff(deadline,time.ticks_ms())
            if wait>0:
                time.sleep_ms(wait)
            else:
                deadline=time.ticks_ms()
    finally:
        player.close()
