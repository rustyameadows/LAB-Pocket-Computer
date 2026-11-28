# Polka Parade, shared fixed-tick rules. The line is stored tail first.
NAMES = ["Daisy Day", "Burr Patch", "Last Dance"]
TARGETS = [[41,23,20,47], [41,16,32,65,19], [40,15,35,66,18,55]]
BURRS = [[], [22,24,49,52,58], [13,22,31,51,59,60,61]]
HOMES = [67,15,64]
PACES = [13,12,11]
KEYS = ["right","down","left","up"]

def enter(n):
    state["level"] = n
    state["line"] = [38]
    state["direction"] = 0
    state["queue"] = []
    state["phase"] = 0
    state["reason"] = "line"
    state["to"] = 38
    state["gathered"] = 0
    state["baby"] = TARGETS[n][0]
    state["mode"] = "ready"
    state["status"] = NAMES[n]
    state["age"] = 0

def init():
    reset_key_lights()
    state["score"] = 0
    enter(0)
    state["mode"] = "cover"
    state["status"] = "Polka Parade"

def head():
    family = state["line"]
    return family[len(family)-1]

def contains(items, target):
    for cell in items:
        if cell == target:
            return True
    return False

def adjacent(at, d):
    if d == 0 and at % 9 < 8:
        return at+1
    if d == 1 and at < 72:
        return at+9
    if d == 2 and at % 9 > 0:
        return at-1
    if d == 3 and at >= 9:
        return at-9
    return -1

def can_enter(dest, growing):
    if dest < 0 or contains(BURRS[state["level"]],dest):
        return False
    family = state["line"]
    for i in range(len(family)):
        if (i > 0 or growing) and dest == family[i]:
            return False
    return True

def next_baby():
    n = state["level"]
    index = state["gathered"]
    if index == len(TARGETS[n]):
        return -1
    first = TARGETS[n][index]
    for i in range(81):
        cell = (first+i)%81
        if cell != HOMES[n] and not contains(state["line"],cell) and not contains(BURRS[n],cell):
            return cell
    return -1

def steer(d):
    turns = state["queue"]
    prev = state["direction"]
    if len(turns) > 0:
        prev = turns[len(turns)-1]
    if len(turns) >= 2 or d == prev:
        return
    if (d+2)%4 == prev:
        return
    turns.append(d)

def key_under(cell):
    return ((cell//9)*3+4)//8*5 + ((cell%9)*4+4)//8

def advance():
    if state["phase"] == 0:
        if len(state["queue"]) > 0:
            state["direction"] = state["queue"].pop(0)
        dest = adjacent(head(),state["direction"])
        if not can_enter(dest,dest == state["baby"]):
            state["reason"] = "line"
            if dest < 0:
                state["reason"] = "edge"
            elif contains(BURRS[state["level"]],dest):
                state["reason"] = "burr"
            state["mode"] = "crash"
            state["status"] = "Try the garden again"
            return
        state["to"] = dest
    state["phase"] += 1
    if state["phase"] < PACES[state["level"]]:
        return
    state["phase"] = 0
    dest = state["to"]
    growing = dest == state["baby"]
    if not growing:
        state["line"].pop(0)
    state["line"].append(dest)
    if growing:
        ripple(key_under(dest),False)
        state["gathered"] += 1
        state["baby"] = next_baby()
    elif state["baby"] < 0 and dest == HOMES[state["level"]]:
        ripple(key_under(dest),True)
        state["score"] += state["gathered"]
        state["mode"] = "home"
        state["status"] = "Everyone is home"
        if state["level"] == len(NAMES)-1:
            state["mode"] = "finish"
            state["status"] = "Parade complete"

def play_tick():
    mode = state["mode"]
    confirm = pressed("a") or pressed("start")
    if mode == "cover":
        if confirm:
            enter(0)
        return
    if mode == "home":
        if confirm:
            enter(state["level"]+1)
        return
    if mode == "finish":
        if confirm:
            init()
        return
    if mode == "crash":
        if confirm:
            enter(state["level"])
        return
    if mode == "pause":
        if confirm:
            state["mode"] = "play"
            state["status"] = NAMES[state["level"]]
        return
    if mode == "play" and confirm:
        state["mode"] = "pause"
        state["status"] = "Paused"
        return
    state["age"] = (state["age"]+1)%3600
    for d in range(4):
        if pressed(KEYS[d]):
            if state["mode"] == "ready":
                state["direction"] = d
                state["mode"] = "play"
            else:
                steer(d)
    if state["mode"] == "play":
        advance()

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
