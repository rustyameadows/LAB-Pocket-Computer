# Assets use centres in a 720-unit square; both panel sizes use the same composition.
def digits(value,x,y):
    chars = str(value)
    for i in range(len(chars)):
        stamp("n" + chars[i], x+(2*i-len(chars)+1)*9, y)

def paint():
    mode = state["mode"]
    if mode != "play":
        scene(mode)
        if mode == "delivered":
            digits(state["moves"],161,554)
            digits(PAR[state["route"]],474,554)
        elif mode == "finished":
            digits(state["perfect"],483,555)
        return
    rid = state["route"]
    scene("board"+str(rid))
    digits(state["letters"],601,74)
    digits(state["total"],660,74)
    cells = garden()
    for i in range(20):
        cell = cells[i]
        if cell != ".":
            x = XY[rid][i][0]
            y = XY[rid][i][1]
            if cell == "S":
                stamp("box",x,y)
            elif cell == "H":
                stamp("home",x,y)
            elif marked(state["closed"],i):
                stamp("bud",x,y+10)
            elif cell == "+":
                stamp("daisy",x,y)
            else:
                stamp("poppy",x,y)
            if cell == "*" and state["at"] != i and not marked(state["closed"],i):
                stamp("letter",x+15,y-19)
    at = state["at"]
    dest = XY[rid][at]
    origin = XY[rid][state["old"]]
    f = state["flight"]
    bx = (origin[0]*f+dest[0]*(8-f))//8
    by = (origin[1]*f+dest[1]*(8-f))//8-32-f*(8-f)*3
    pose = "idle"
    if f >= 7:
        pose = "crouch"
    elif f >= 5:
        pose = "rise"
    elif f >= 3:
        pose = "fly"
    elif f >= 1:
        pose = "land"
    elif cells[at] == "*":
        pose = "proud"
    if state["facing"] < 0:
        pose = pose+"L"
    stamp(pose,bx,by)
    hint = state["notice"]
    if hint == "":
        if not can_leave() and f == 0:
            hint = "stuck"
        elif state["letters"] == state["total"]:
            hint = "allmail"
        else:
            hint = "collect"
    stamp(hint,360,649)
