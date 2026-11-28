"""Application lifecycle, Pocket launcher, and physical key diagnostics."""
from visual import PAPER, INK, ACCENT, MUTED, RULE
from instruments import Clock, Weather, Battery, Camera
from messenger import Inbox, Comms
from tools_games import Color, Timer, Calculator, Pong, Snake

# Row-major keypad wiring already used by LAB Studio.
ACTIONS = {2:"up",4:"select",5:"start",6:"left",7:"down",8:"right",9:"b",10:"a"}
NUMBERS = {value:key for key,value in ACTIONS.items()}

class KeyMatrix:
    def __init__(self, services):
        self.counts = [0]*20
        self.last = 0
        self.mask = 0

    def sample(self, mask):
        new = mask & ~self.mask
        for i in range(20):
            if new & (1 << i):
                self.counts[i] += 1
                self.last = i+1
        self.mask = mask

    def input(self, key):
        pass

    def draw(self, c):
        c.header("Hardware", "Key matrix")
        for i,count in enumerate(self.counts):
            x,y = 12+i%5*44, 52+i//5*32
            held = self.mask & (1 << i)
            if held or count:
                c.rect(x,y,39,27,ACCENT if held else INK)
            else:
                c.box(x,y,39,27,RULE)
            ink = PAPER if count and not held else INK
            c.text(x+4,y+6,"%02d" % (i+1),ink,2)
            if count:
                c.disc(x+33,y+6,1.4,INK if held else ACCENT)
        c.rect(12,183,216,26,INK)
        c.text(17,191,"Last key",PAPER)
        c.text(61,188,"%02d"%self.last if self.last else "—",ACCENT,2)
        c.right(222,191,"%02d / 20 tested" % sum(1 for n in self.counts if n),PAPER)
        c.footer("Press a key","Start + Select   Index")

CATALOG = (
    ("clock","Clock","Time",Clock), ("weather","Weather","Forecast",Weather),
    ("inbox","Notifications","Inbox",Inbox), ("comms","Comms","Messages",Comms),
    ("battery","Battery","Power",Battery), ("camera","Camera","Imaging",Camera),
    ("color","Color Explorer","RGB",Color), ("timer","Chronograph","Timing",Timer),
    ("calc","Calculator","Arithmetic",Calculator), ("keys","Key Matrix","Hardware",KeyMatrix),
    ("pong","Orbit Pong","Arcade",Pong), ("snake","Grid Snake","Arcade",Snake),
)
PAGE_SIZE = 4

# Small functional pictograms on the index. A coordinate unit is two logical pixels.
ICONS = {
    "clock": ((2,1,8,1),(8,1,10,3),(10,3,10,8),(10,8,8,10),(8,10,3,10),(3,10,1,8),(1,8,1,3),(1,3,3,1),(5,3,5,6),(5,6,8,6)),
    "weather": ((1,8,2,5),(2,5,4,5),(4,5,5,3),(5,3,8,3),(8,3,9,5),(9,5,10,5),(10,5,11,8),(11,8,1,8)),
    "inbox": ((1,3,10,3),(1,3,1,9),(1,9,10,9),(10,9,10,3),(1,3,5,6),(5,6,10,3)),
    "comms": ((1,3,8,3),(1,3,1,7),(1,7,3,7),(3,7,3,9),(3,9,5,7),(5,7,8,7),(8,7,8,3),(7,9,10,9),(10,9,10,5)),
    "battery": ((1,3,9,3),(9,3,9,8),(9,8,1,8),(1,8,1,3),(10,5,10,6),(3,5,3,6),(5,5,5,6)),
    "camera": ((1,4,10,4),(1,4,1,9),(1,9,10,9),(10,9,10,4),(3,4,4,2),(4,2,7,2),(7,2,8,4),(5,5,7,5),(7,5,7,7),(7,7,5,7),(5,7,5,5)),
    "color": ((1,7,5,3),(5,3,8,6),(8,6,4,10),(4,10,1,7),(6,2,8,0),(8,0,11,3),(11,3,9,5)),
    "timer": ((3,1,8,1),(5,1,5,3),(2,4,8,4),(8,4,10,6),(10,6,9,9),(9,9,7,10),(7,10,3,10),(3,10,1,8),(1,8,1,6),(1,6,2,4),(5,7,7,5)),
    "calc": ((2,1,9,1),(9,1,9,10),(9,10,2,10),(2,10,2,1),(3,4,8,4),(4,6,4,6),(7,6,7,6),(4,8,4,8),(7,8,7,8)),
    "keys": ((1,2,10,2),(1,5,10,5),(1,8,10,8),(2,1,2,9),(5,1,5,9),(8,1,8,9)),
    "pong": ((1,5,1,9),(10,2,10,6),(4,6,5,6),(5,6,5,7),(5,7,4,7),(4,7,4,6)),
    "snake": ((1,8,5,8),(5,8,5,4),(5,4,9,4),(9,4,9,2),(2,2,2,2)),
}

class PocketSuite:
    def __init__(self, services):
        self.services = services
        self.apps = {}
        self.selected = 0
        self.active = None
        self.mask = 0
        self.chord = False
        self.repeat_at = 0

    def open(self, slug):
        if slug == "home":
            return self.home()
        index = next(i for i in range(len(CATALOG)) if CATALOG[i][0] == slug)
        self.home()
        if slug not in self.apps:
            self.apps[slug] = CATALOG[index][3](self.services)
        self.selected, self.active = index, slug
        enter = getattr(self.apps[slug], "enter", None)
        if enter:
            enter()

    def home(self):
        if self.active:
            leave = getattr(self.apps[self.active], "leave", None)
            if leave:
                leave()
        self.active = None

    def press(self, key):
        if key == "home":
            self.home()
        elif self.active is None:
            if key in ("up", "down", "left", "right"):
                self.selected = (self.selected + {"up":-1,"down":1,"left":-PAGE_SIZE,"right":PAGE_SIZE}[key]) % len(CATALOG)
            elif key in ("a","start"):
                self.open(CATALOG[self.selected][0])
        else:
            self.apps[self.active].input(key)

    def sample_keys(self, mask):
        mask &= 0xfffff
        if self.active == "keys":
            self.apps["keys"].sample(mask)
        home_bits = (1 << 3) | (1 << 4)
        if mask & home_bits == home_bits:
            if not self.chord:
                self.home()
            self.chord = True
        elif self.chord:
            if not mask & home_bits:
                self.chord = False
        else:
            for i in range(20):
                if mask & ~self.mask & (1 << i):
                    self.press(ACTIONS.get(i+1,"key%02d" % (i+1)))
        dirs = mask & ((1<<1)|(1<<5)|(1<<6)|(1<<7))
        now = self.services.now_ms()
        if self.chord or mask != self.mask or not dirs or mask != dirs:
            self.repeat_at = now + 350
        elif now >= self.repeat_at and dirs & (dirs-1) == 0:
            for number in (2,6,7,8):
                if dirs == 1<<(number-1):
                    self.press(ACTIONS[number])
            self.repeat_at = now + 95
        self.mask = mask

    def update(self):
        self.services.poll()
        if self.active:
            update = getattr(self.apps[self.active], "update", None)
            if update:
                update()

    def draw(self, c):
        if self.active:
            self.apps[self.active].draw(c)
            return
        page = self.selected // PAGE_SIZE
        c.header("Pocket computer", "Applications")
        c.right(228,7,"%d / %d" % (page+1,(len(CATALOG)+PAGE_SIZE-1)//PAGE_SIZE),MUTED)
        for row in range(PAGE_SIZE):
            index = page*PAGE_SIZE + row
            slug,title,category,_ = CATALOG[index]
            y = 50+row*40
            current = index == self.selected
            if current:
                c.rect(12,y,216,36,ACCENT)
            else:
                c.line(12,y+36,227,y+36,RULE,0.5)
            for x1,y1,x2,y2 in ICONS[slug]:
                c.line(17+x1*2,y+6+y1*2,17+x2*2,y+6+y2*2,INK,1.15)
            c.text(49,y+4,title,INK,2)
            c.text(50,y+23,category,MUTED)
            if current:
                c.right(221,y+12,"→",INK)
        c.footer("↑↓ Select     A Open","←→ Page")
