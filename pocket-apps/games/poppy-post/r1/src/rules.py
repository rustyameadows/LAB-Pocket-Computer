# Poppy Post. Shared 30 Hz rules for the Pocket cartridge, native player and browser.
# S is the postbox, H is home, + a reusable daisy, r a folding poppy, * a letter.
NAMES = ["First Class", "The Daisy Chain", "Return Address", "The Long Way", "Special Delivery", "Last Post"]
GARDENS = [
    "....." ".S*r." ".+.*." "..+H.",
    "..*H." ".r+r." ".S*.." "..r..",
    ".*rH." ".+*r." ".r+*." ".Sr..",
    ".r*H." ".+r+r" ".r*r*" ".Sr+.",
    ".Srr*" ".+*+r" ".r.r+" ".H*rr",
    ".r*+H" "*+r*r" "rr+rr" "S*rr."
]
BITS = [1,2,4,8,16,32,64,128,256,512,1024,2048,4096,8192,16384,32768,65536,131072,262144,524288]

def garden():
    return GARDENS[state["route"]]

def marked(mask, cell):
    return mask // BITS[cell] % 2

def neighbor(cell, dx, dy):
    x = cell % 5 + dx
    y = cell // 5 + dy
    if x < 0 or x > 4 or y < 0 or y > 3:
        return -1
    return y * 5 + x

def enter_route(n):
    state["route"] = n
    board = garden()
    state["total"] = 0
    for i in range(20):
        if board[i] == "S":
            state["at"] = i
        if board[i] == "*":
            state["total"] += 1
    state["old"] = state["at"]
    state["closed"] = 0
    state["letters"] = 0
    state["moves"] = 0
    state["trail"] = []
    state["flight"] = 0
    state["facing"] = 1
    state["notice"] = ""
    state["notice_ticks"] = 0
    state["buffer"] = ""
    state["mode"] = "play"
    state["status"] = NAMES[n]

def init():
    state["score"] = 0
    state["perfect"] = 0
    enter_route(0)
    state["mode"] = "cover"
    state["status"] = "Poppy Post"

def note(words):
    state["notice"] = words
    state["notice_ticks"] = 42

def open_cell(cell):
    if cell < 0:
        return False
    tile = garden()[cell]
    if tile == "." or marked(state["closed"],cell):
        return False
    return tile != "H" or state["letters"] == state["total"]

def can_leave():
    here = state["at"]
    return open_cell(neighbor(here,1,0)) or open_cell(neighbor(here,-1,0)) or open_cell(neighbor(here,0,1)) or open_cell(neighbor(here,0,-1))

def hop(dx, dy):
    here = state["at"]
    to = neighbor(here,dx,dy)
    if not open_cell(to):
        if to >= 0 and garden()[to] == "H":
            note("letters")
        else:
            note("path")
        return
    if len(state["trail"]) == 256:
        state["trail"].pop(0)
    state["trail"].append([here,state["closed"],state["letters"],state["facing"]])
    if garden()[here] == "r" or garden()[here] == "*":
        state["closed"] += BITS[here]
    state["old"] = here
    state["at"] = to
    state["flight"] = 8
    state["moves"] += 1
    if dx != 0:
        state["facing"] = dx
    if garden()[to] == "*":
        state["letters"] += 1
    state["notice"] = ""

def undo():
    if len(state["trail"]) == 0:
        return
    last = state["trail"].pop()
    state["at"] = last[0]
    state["old"] = last[0]
    state["closed"] = last[1]
    state["letters"] = last[2]
    state["facing"] = last[3]
    state["moves"] -= 1
    state["flight"] = 0
    state["notice"] = ""
    state["buffer"] = ""

def direction(key):
    if key == "left":
        hop(-1,0)
    elif key == "right":
        hop(1,0)
    elif key == "up":
        hop(0,-1)
    elif key == "down":
        hop(0,1)

def update():
    mode = state["mode"]
    if mode == "cover":
        if pressed("a") or pressed("start"):
            state["mode"] = "guide"
            state["status"] = "Flight school"
        return
    if mode == "guide":
        if pressed("a") or pressed("start"):
            enter_route(0)
        return
    if mode == "delivered":
        if pressed("a") or pressed("start"):
            if state["route"] == len(GARDENS)-1:
                state["mode"] = "finished"
                state["status"] = "Post round complete"
            else:
                enter_route(state["route"]+1)
        return
    if mode == "finished":
        if pressed("a") or pressed("start"):
            init()
        return
    if mode == "pause":
        if pressed("a") or pressed("start"):
            state["mode"] = "play"
            state["status"] = NAMES[state["route"]]
        elif pressed("b"):
            enter_route(state["route"])
        return
    if pressed("start"):
        state["mode"] = "pause"
        state["status"] = "Paused"
        state["buffer"] = ""
        return
    if pressed("b"):
        undo()
        return
    if state["notice_ticks"] > 0:
        state["notice_ticks"] -= 1
        if state["notice_ticks"] == 0:
            state["notice"] = ""
    for key in ["left","right","up","down"]:
        if pressed(key):
            state["buffer"] = key
            break
    if state["flight"] > 0:
        state["flight"] -= 1
        if state["flight"] == 0:
            if garden()[state["at"]] == "H":
                state["mode"] = "delivered"
                state["status"] = "Delivered"
                state["score"] += state["total"]
                if state["moves"] == PAR[state["route"]]:
                    state["perfect"] += 1
                state["buffer"] = ""
            elif not can_leave():
                note("stuck")
        return
    if state["buffer"] != "":
        action = state["buffer"]
        state["buffer"] = ""
        direction(action)
