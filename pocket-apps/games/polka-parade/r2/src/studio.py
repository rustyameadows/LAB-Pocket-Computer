# Studio draws the shared scene list on its 160-square cartridge canvas.
def ink(name,cx,cy):
    rows=PIX[name]
    for y in range(len(rows)):
        row=rows[y]
        for n in range(0,len(row),3):
            x=CODE[row[n]]
            w=CODE[row[n+1]]
            rect(cx-WIDTH[name]//2+x,cy-len(rows)//2+y,w,1,COL[CODE[row[n+2]]])

def menu(title,action):
    rect(0,101,160,59,"#fff4d7")
    text(5,108,title,"#211c18",2)
    rect(6,137,148,15,"#211c18")
    text(12,142,action,"#fff4d7")

def scene(name):
    clear("#ab271f")
    if name=="cover" or name=="finish" or name=="home0" or name=="home1":
        ink("bigflower",81,50)
        for i in range(4):
            ink("baby0",26+i*18,75-i*3)
        ink("lead00",101,57)
        if name=="cover":
            menu("POLKA PARADE","A   JOIN THE PARADE")
        elif name=="finish":
            menu("HOME TOGETHER","A   PLAY AGAIN")
        else:
            menu("ALL IN A ROW","A   NEXT GARDEN")
        return
    n=state["level"]
    text(7,6,NAMES[n],"#fff4d7",2)
    text(132,7,"/"+str(len(TARGETS[n])),"#fff4d7")
    rect(15,17,130,130,"#211c18")
    rect(16,18,128,128,"#fff4d7")
    for i in range(81):
        pixel((104+i%9*64)*160//720,(111+i//9*64)*160//720,"#c8aa82")
    for cell in BURRS[n]:
        x=(104+(cell%9)*64)*160//720
        y=(111+(cell//9)*64)*160//720
        rect(x-3,y-3,7,7,"#211c18")
        line(x-5,y,x+5,y,"#211c18")
        line(x,y-5,x,y+5,"#211c18")

def stamp(name,cx,cy):
    x=cx*160//720
    y=cy*160//720
    if name=="pause" or name=="edge" or name=="burr" or name=="line":
        rect(13,58,134,45,"#211c18")
        rect(15,60,130,41,"#fff4d7")
        title="TANGLED UP!"
        action="A  TRY AGAIN"
        if name=="pause":
            title="PAUSED"
            action="A  RESUME"
        elif name=="edge":
            title="OVER THE EDGE!"
        elif name=="burr":
            title="PRICKLES!"
        text(24,66,title,"#211c18",2)
        text(24,87,action,"#ab271f")
    elif name=="begin":
        text(22,151,"CHOOSE A DIRECTION TO START","#fff4d7")
    elif name=="return":
        text(22,151,"LEAD THEM TO THE DAISY","#fff4d7")
    elif name=="find":
        text(20,151,"FIND THE BABY WITH RED RAYS","#fff4d7")
    elif name[0]=="n":
        text(x,y-2,str(state["gathered"]),"#fff4d7")
    elif name=="waiting0" or name=="waiting1":
        ink("baby0",x,y)
        r=6
        if name=="waiting1":
            r=7
        for dx in [-1,1]:
            pixel(x+dx*r,y,"#aa201c")
            pixel(x,y+dx*r,"#aa201c")
            pixel(x+dx*(r-1),y+dx*(r-1),"#aa201c")
            pixel(x+dx*(r-1),y-dx*(r-1),"#aa201c")
    elif name=="flower0" or name=="flower1":
        ink("flower",x,y)
    else:
        ink(name,x,y)

def draw():
    paint()
