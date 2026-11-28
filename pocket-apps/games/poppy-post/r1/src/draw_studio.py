# Pocket Studio's compact renderer. Ink runs are sampled from the production sprites.
def sprite(kind,cx,cy,flip):
    rows = INK_RUNS[kind]
    w = INK_WIDTH[kind]
    for y in range(len(rows)):
        row = rows[y]
        for n in range(0,len(row),3):
            x = ABC[row[n]]
            width = ABC[row[n+1]]
            if flip:
                x = w-width-x
            rect(cx-w//2+x,cy-len(rows)//2+y,width,1,PALETTE[ABC[row[n+2]]])

def draw():
    clear("#fff6e6")
    mode = state["mode"]
    if mode == "cover" or mode == "guide":
        text(9,9,"LADYBUG POST OFFICE","#b92b28")
        line(9,20,150,20,"#312a22")
        if mode == "cover":
            text(7,29,"POPPY POST","#28231d",3)
            sprite("fly",71,78,False)
            sprite("letter",93,91,False)
            text(27,111,"SIX FLOWER ROUTES","#28231d")
            text(28,140,"A  START THE ROUND","#b92b28")
        else:
            text(10,30,"FLIGHT SCHOOL","#28231d",2)
            text(10,58,"ARROWS HOP ALONG PATHS","#29241e")
            text(10,75,"COLLECT EVERY LETTER","#29241e")
            text(10,90,"RED POPPIES FOLD BEHIND YOU","#b92b28")
            text(10,105,"WHITE DAISIES STAY OPEN","#29241e")
            text(10,120,"LAND AT THE COTTAGE","#29241e")
            text(10,141,"A  FLY     B  UNDO A HOP","#b92b28")
        return
    if mode != "play":
        if mode == "pause":
            text(12,22,"TEA BREAK","#28231d",3)
            text(16,107,"A  RESUME","#28231d")
            text(16,124,"B  RESTART ROUTE","#b92b28")
        elif mode == "delivered":
            text(10,23,"DELIVERED!","#b92b28",3)
            text(17,107,"HOPS  "+str(state["moves"])+"   PAR  "+str(PAR[state["route"]]),"#28231d")
            text(17,130,"A  CONTINUE","#b92b28")
        else:
            text(10,22,"HOME FOR TEA","#28231d",2)
            text(11,106,"FIRST CLASS  "+str(state["perfect"])+" / 6","#28231d")
            text(16,130,"A  PLAY AGAIN","#b92b28")
        sprite("proud",80,69,False)
        return
    rid = state["route"]
    text(5,5,NAMES[rid],"#28231d")
    text(121,5,str(state["letters"])+"/"+str(state["total"]),"#b92b28")
    line(5,14,155,14,"#887866")
    for i in range(20):
        c = garden()[i]
        if c != ".":
            x = XY[rid][i][0]*160//720
            y = XY[rid][i][1]*160//720
            for j in [neighbor(i,1,0),neighbor(i,0,1)]:
                if j >= 0 and garden()[j] != ".":
                    ex = XY[rid][j][0]*160//720
                    ey = XY[rid][j][1]*160//720
                    for k in range(1,9):
                        pixel((x*(9-k)+ex*k)//9,(y*(9-k)+ey*k)//9,"#847766")
    for i in range(20):
        c = garden()[i]
        if c != ".":
            x = XY[rid][i][0]*160//720
            y = XY[rid][i][1]*160//720
            kind = "poppy"
            if c == "S":
                kind = "box"
            elif c == "H":
                kind = "home"
            elif marked(state["closed"],i):
                kind = "bud"
            elif c == "+":
                kind = "daisy"
            sprite(kind,x,y,False)
            if c == "*" and state["at"] != i and not marked(state["closed"],i):
                sprite("letter",x+3,y-3,False)
    at = state["at"]
    f = state["flight"]
    origin = XY[rid][state["old"]]
    dest = XY[rid][at]
    bx = (origin[0]*f+dest[0]*(8-f))*160//5760
    by = ((origin[1]*f+dest[1]*(8-f))//8-32-f*(8-f)*3)*160//720
    kind = "idle"
    if f > 0:
        kind = "fly"
    elif garden()[at] == "*":
        kind = "proud"
    sprite(kind,bx,by,state["facing"]<0)
    line(5,140,155,140,"#887866")
    words = "GATHER MAIL   B UNDO"
    if state["letters"] == state["total"]:
        words = "TO THE COTTAGE   B UNDO"
    if state["notice"] == "letters":
        words = "GATHER EVERY LETTER FIRST"
    elif state["notice"] == "stuck" or not can_leave():
        words = "PETALS FOLDED   B UNDO"
    text(6,147,words,"#a92523")
