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
    reset_key_lights()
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

def play_tick():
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
            if garden()[state["at"]] == "*":
                ripple(state["at"],False)
            if garden()[state["at"]] == "H":
                ripple(state["at"],True)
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

# Shared LAB game API. Distances use the physical 13.5 by 17 mm key pitch.
# Rows give the time in 30 Hz ticks for the red wavefront to reach each key.
RIPPLE_DELAYS = [[0, 4, 7, 11, 15, 5, 6, 9, 12, 16, 9, 10, 12, 14, 17, 14, 14, 16, 18, 20], [4, 0, 4, 7, 11, 6, 5, 6, 9, 12, 10, 9, 10, 12, 14, 14, 14, 14, 16, 18], [7, 4, 0, 4, 7, 9, 6, 5, 6, 9, 12, 10, 9, 10, 12, 16, 14, 14, 14, 16], [11, 7, 4, 0, 4, 12, 9, 6, 5, 6, 14, 12, 10, 9, 10, 18, 16, 14, 14, 14], [15, 11, 7, 4, 0, 16, 12, 9, 6, 5, 17, 14, 12, 10, 9, 20, 18, 16, 14, 14], [5, 6, 9, 12, 16, 0, 4, 7, 11, 15, 5, 6, 9, 12, 16, 9, 10, 12, 14, 17], [6, 5, 6, 9, 12, 4, 0, 4, 7, 11, 6, 5, 6, 9, 12, 10, 9, 10, 12, 14], [9, 6, 5, 6, 9, 7, 4, 0, 4, 7, 9, 6, 5, 6, 9, 12, 10, 9, 10, 12], [12, 9, 6, 5, 6, 11, 7, 4, 0, 4, 12, 9, 6, 5, 6, 14, 12, 10, 9, 10], [16, 12, 9, 6, 5, 15, 11, 7, 4, 0, 16, 12, 9, 6, 5, 17, 14, 12, 10, 9], [9, 10, 12, 14, 17, 5, 6, 9, 12, 16, 0, 4, 7, 11, 15, 5, 6, 9, 12, 16], [10, 9, 10, 12, 14, 6, 5, 6, 9, 12, 4, 0, 4, 7, 11, 6, 5, 6, 9, 12], [12, 10, 9, 10, 12, 9, 6, 5, 6, 9, 7, 4, 0, 4, 7, 9, 6, 5, 6, 9], [14, 12, 10, 9, 10, 12, 9, 6, 5, 6, 11, 7, 4, 0, 4, 12, 9, 6, 5, 6], [17, 14, 12, 10, 9, 16, 12, 9, 6, 5, 15, 11, 7, 4, 0, 16, 12, 9, 6, 5], [14, 14, 16, 18, 20, 9, 10, 12, 14, 17, 5, 6, 9, 12, 16, 0, 4, 7, 11, 15], [14, 14, 14, 16, 18, 10, 9, 10, 12, 14, 6, 5, 6, 9, 12, 4, 0, 4, 7, 11], [16, 14, 14, 14, 16, 12, 10, 9, 10, 12, 9, 6, 5, 6, 9, 7, 4, 0, 4, 7], [18, 16, 14, 14, 14, 14, 12, 10, 9, 10, 12, 9, 6, 5, 6, 11, 7, 4, 0, 4], [20, 18, 16, 14, 14, 17, 14, 12, 10, 9, 16, 12, 9, 6, 5, 15, 11, 7, 4, 0]]
RED_INK = ["#280202","#470303","#690303","#8a0404","#ae0505","#ce0606","#e90808","#ff1010"]
WHITE_INK = ["#393939","#565656","#727272","#909090","#b0b0b0","#cecece","#e9e9e9","#ffffff"]
REST_INK = ["#400404","#494949","#260202","#260202","#494949",
            "#494949","#494949","#494949","#3c0505","#590606",
            "#210202","#260202","#383838","#260202","#210202",
            "#383838","#210202","#260202","#210202","#383838"]
# The leading edge arrives quickly. The tail falls away over a third of a second.
PICKUP = [4,7,8,8,7,6,5,4,3,2,1]
FINISH = [5,8,8,8,7,6,5,4,3,2,1,0,-2,-4,-6,-7,-6,-4,-2,-1]

# The two rails follow the left and right edges of the same wave. Their
# normalized longitudinal positions come from the four-inch R4 LED centers.
REAR_NAMES = ['rear01', 'rear02', 'rear03', 'rear04', 'rear05', 'rear06', 'rear07', 'rear08', 'rear09', 'rear10', 'rear11', 'rear12']
REAR_DELAYS = [[0, 3, 6, 8, 11, 14, 20, 19, 17, 16, 15, 15], [4, 5, 7, 9, 12, 14, 18, 16, 14, 12, 11, 11], [7, 8, 9, 11, 13, 16, 16, 13, 11, 9, 8, 7], [11, 11, 12, 14, 16, 18, 14, 12, 9, 7, 5, 4], [15, 15, 16, 17, 19, 20, 14, 11, 8, 6, 3, 0], [5, 2, 1, 4, 7, 9, 17, 16, 15, 15, 15, 16], [6, 4, 4, 5, 7, 10, 14, 13, 12, 11, 11, 12], [9, 8, 7, 8, 10, 12, 12, 10, 8, 7, 8, 9], [12, 11, 11, 12, 13, 14, 10, 7, 5, 4, 4, 6], [16, 15, 15, 15, 16, 17, 9, 7, 4, 1, 2, 5], [9, 7, 4, 1, 2, 5, 16, 15, 15, 15, 16, 17], [10, 8, 5, 4, 4, 6, 12, 11, 11, 12, 13, 14], [12, 10, 8, 7, 8, 9, 9, 8, 7, 8, 10, 12], [14, 13, 12, 11, 11, 12, 6, 4, 4, 5, 8, 10], [17, 16, 15, 15, 15, 16, 5, 2, 1, 4, 7, 9], [14, 11, 8, 6, 3, 0, 15, 15, 16, 17, 19, 20], [14, 12, 9, 7, 5, 4, 11, 11, 12, 14, 16, 18], [16, 13, 11, 9, 8, 7, 7, 8, 9, 11, 13, 16], [18, 16, 14, 12, 11, 11, 4, 5, 7, 9, 12, 14], [20, 19, 17, 16, 15, 15, 0, 3, 6, 8, 11, 14]]
REAR_REST = ["#300202","#101010","#300202","#101010","#300202","#101010",
             "#101010","#300202","#101010","#300202","#101010","#300202"]

def lamp_color(k,delays,rest):
    best = 0
    for wave in state["ripples"]:
        age = wave[1]-delays[wave[0]][k]
        envelope = PICKUP
        if wave[2]:
            envelope = FINISH
        if age>=0 and age<len(envelope):
            value = envelope[age]
            if abs(value)>=abs(best):
                best = value
    if best>0:
        return RED_INK[best-1]
    if best<0:
        return WHITE_INK[-best-1]
    return rest[k]

def paint_key_lights():
    for k in range(20):
        led(k+1,lamp_color(k,RIPPLE_DELAYS,REST_INK))
    for k in range(12):
        state[REAR_NAMES[k]] = lamp_color(k,REAR_DELAYS,REAR_REST)

def reset_key_lights():
    state["ripples"] = []
    paint_key_lights()

def ripple(origin,celebration):
    waves = state["ripples"]
    if len(waves)>=3:
        waves.pop(0)
    waves.append([origin,0,celebration])

def tick_key_lights():
    waves = state["ripples"]
    if len(waves)>0:
        paint_key_lights()
        for wave in waves:
            wave[1]+=1
        if waves[0][1]>41:
            waves.pop(0)
        if len(waves)==0:
            paint_key_lights()

def update():
    play_tick()
    tick_key_lights()
