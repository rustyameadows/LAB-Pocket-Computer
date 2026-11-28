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
        state["gathered"] += 1
        state["baby"] = next_baby()
    elif state["baby"] < 0 and dest == HOMES[state["level"]]:
        state["score"] += state["gathered"]
        state["mode"] = "home"
        state["status"] = "Everyone is home"
        if state["level"] == len(NAMES)-1:
            state["mode"] = "finish"
            state["status"] = "Parade complete"

def update():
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
