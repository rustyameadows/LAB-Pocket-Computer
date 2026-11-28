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
    def __init__(self, board, folder='.', write_leds=None, write_board_leds=None):
        self.board = board
        self.write_leds = write_leds if write_leds is not None else getattr(board, "write_key_leds", None)
        self.write_board_leds = write_board_leds
        if self.write_board_leds is None:
            if write_leds is not None:
                self.write_board_leds = getattr(write_leds, "write_board_leds", None)
            else:
                self.write_board_leds = getattr(board, "write_board_leds", None)
        self.write_perimeter = getattr(board, "write_perimeter", None)
        self.last_rear = None
        self.colors = {}
        self.lamps = [(0,0,0)] * 20
        self.lamps_changed = False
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
        game.led = self.led
        game.pressed = self.pressed
        game.scene = self.scene
        game.stamp = self.stamp
        game.init()

    def rgb(self,color):
        rgb = self.colors.get(color)
        if rgb is None:
            rgb = (int(color[1:3],16),int(color[3:5],16),int(color[5:7],16))
            self.colors[color] = rgb
        return rgb

    def led(self,key,color):
        rgb = self.rgb(color)
        if self.lamps[key-1] != rgb:
            self.lamps[key-1] = rgb
            self.lamps_changed = True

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
        rear = tuple(self.rgb(game.state[name]) for name in game.REAR_NAMES)
        if self.lamps_changed or rear != self.last_rear:
            if self.write_board_leds is not None:
                self.write_board_leds(rear + tuple(self.lamps))
            else:
                if self.write_perimeter is not None and rear != self.last_rear:
                    self.write_perimeter(rear)
                if self.write_leds is not None and self.lamps_changed:
                    self.write_leds(tuple(self.lamps))
            self.last_rear = rear
            self.lamps_changed = False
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
        off = (0,0,0)
        if self.write_board_leds is not None:
            self.write_board_leds((off,)*32)
        else:
            if self.write_perimeter is not None:
                self.write_perimeter((off,)*12)
            if self.write_leds is not None:
                self.write_leds((off,)*20)

def r4_game_leds(pixels):
    """Latch all twelve rear and twenty front RGB values together in PCB order."""
    if len(pixels) < 32:
        raise ValueError("R4 requires 32 pixels")
    def present(frame):
        if len(frame) != 32:
            raise ValueError("Expected twelve rear and twenty key LEDs")
        for i in range(32):
            pixels[i] = frame[i]
        pixels.write()
    return present

class r4_key_leds:
    """Accept the earlier twenty-key API and expose the full board to Player."""
    def __init__(self,pixels):
        self.pixels = pixels
        self.write_board_leds = r4_game_leds(pixels)
    def __call__(self,frame):
        if len(frame) != 20:
            raise ValueError("Expected twenty key LEDs")
        for i in range(20):
            self.pixels[12+i] = frame[i]
        self.pixels.write()

def run(board,folder='.',write_leds=None,write_board_leds=None):
    player=Player(board,folder,write_leds,write_board_leds)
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
