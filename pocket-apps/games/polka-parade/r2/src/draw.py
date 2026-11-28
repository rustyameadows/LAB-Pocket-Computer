def direction_between(a,b):
    if b==a+1:
        return 0
    if b==a+9:
        return 1
    if b==a-1:
        return 2
    if b==a-9:
        return 3
    return state["direction"]

def draw_line():
    family=state["line"]
    phase=state["phase"]
    pace=PACES[state["level"]]
    for i in range(len(family)):
        cell=family[i]
        lead=i==len(family)-1
        dest=state["to"]
        if not lead:
            dest=family[i+1]
        facing=direction_between(cell,dest)
        if lead:
            facing=state["direction"]
        x=104+64*(cell%9)+((dest%9)-(cell%9))*64*phase//pace
        y=111+64*(cell//9)+((dest//9)-(cell//9))*64*phase//pace
        role="baby"
        if lead:
            role="lead"+str((state["age"]//5)%2)
        stamp(role+str(facing),x,y)

def paint():
    mode=state["mode"]
    level=state["level"]
    if mode=="home":
        scene("home"+str(level))
        return
    if mode=="cover" or mode=="finish":
        scene(mode)
        return
    scene("garden"+str(level))
    baby=state["baby"]
    if baby>=0:
        stamp("waiting"+str((state["age"]//12)%2),104+64*(baby%9),111+64*(baby//9))
    else:
        dest=HOMES[level]
        stamp("flower"+str((state["age"]//12)%2),104+64*(dest%9),111+64*(dest//9))
    draw_line()
    stamp("n"+str(state["gathered"]),559,40)
    if mode=="ready":
        stamp("begin",360,689)
    elif baby<0:
        stamp("return",360,689)
    else:
        stamp("find",360,689)
    if mode=="crash":
        stamp(state["reason"],360,360)
    elif mode=="pause":
        stamp(mode,360,360)
