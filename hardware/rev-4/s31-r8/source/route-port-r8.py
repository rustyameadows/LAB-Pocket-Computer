"""Route the two sockets on the host's existing eight-layer stack.
Escape the QFN and both sockets locally, then route inner-layer point pairs
around the actual through-holes, vias, machined slots and antenna keepout.
"""
import heapq
import math
import numpy as np
import pcbnew as k

def vec(x,y):
    return k.VECTOR2I(round(x*1_000_000),round(y*1_000_000))

def xy(point):
    return point.x/1e6,point.y/1e6

def trace(board,net,layer,pts,width):
    for a,b in zip(pts,pts[1:]):
        if vec(*a)==vec(*b):continue
        t=k.PCB_TRACK(board)
        t.SetStart(vec(*a));t.SetEnd(vec(*b));t.SetLayer(layer);t.SetNet(net)
        t.SetWidth(k.FromMM(width));board.Add(t)

def via(board,net,pt,diam=.46,drill=.22):
    v=k.PCB_VIA(board);v.SetPosition(vec(*pt));v.SetViaType(k.VIATYPE_THROUGH)
    v.SetWidth(k.FromMM(diam));v.SetDrill(k.FromMM(drill));v.SetNet(net)
    v.SetFrontTentingMode(k.TENTING_MODE_TENTED);v.SetBackTentingMode(k.TENTING_MODE_TENTED);board.Add(v)

class RoutingGrid:
    # 0.2 mm pitch for the uncongested inner runs. Terminal escapes stay at native precision.
    scale=5
    def __init__(self,board,net,layer,width,top):
        self.x0,self.y0=66,math.floor(top)+1
        self.cols,self.rows=366,math.ceil((117-self.y0)*self.scale)+1
        self.block=np.zeros((self.rows,self.cols),dtype=bool)
        margin=.127+width/2+.115
        for t in board.GetTracks():
            if t.GetNetname()==net.GetNetname() or not t.IsOnLayer(layer):continue
            diameter=t.GetWidth(layer) if isinstance(t,k.PCB_VIA) else t.GetWidth()
            radius=diameter/2e6+margin
            self.segment(xy(t.GetStart()),xy(t.GetEnd()),radius)
        for p in board.GetPads():
            if p.GetDrillSize().x and p.GetNetname()!=net.GetNetname():
                bb=p.GetBoundingBox();self.rectangle((*xy(bb.GetOrigin()),*xy(bb.GetEnd())),margin)
        # Obstacles include the whole GNSS body and RF network with room for a return path.
        self.rectangle((93.8,top,111.8,top+17.4),.55)
        for s in board.GetDrawings():
            if s.GetLayer()!=k.Edge_Cuts:continue
            if s.GetShape()==k.SHAPE_T_SEGMENT:
                self.segment(xy(s.GetStart()),xy(s.GetEnd()),.45+width/2)
            else:
                bb=s.GetBoundingBox();self.rectangle((*xy(bb.GetOrigin()),*xy(bb.GetEnd())),.45+width/2)
    def rectangle(self,box,pad):
        x,y,X,Y=box
        ix=max(0,math.ceil((x-pad-self.x0)*self.scale));jx=min(self.cols,math.floor((X+pad-self.x0)*self.scale)+1)
        iy=max(0,math.ceil((y-pad-self.y0)*self.scale));jy=min(self.rows,math.floor((Y+pad-self.y0)*self.scale)+1)
        if ix<jx and iy<jy:self.block[iy:jy,ix:jx]=True
    def segment(self,a,b,radius):
        x,y=a;X,Y=b
        ix=max(0,math.floor((min(x,X)-radius-self.x0)*self.scale));jx=min(self.cols,math.ceil((max(x,X)+radius-self.x0)*self.scale)+1)
        iy=max(0,math.floor((min(y,Y)-radius-self.y0)*self.scale));jy=min(self.rows,math.ceil((max(y,Y)+radius-self.y0)*self.scale)+1)
        if ix>=jx or iy>=jy:return
        ys,xs=np.ogrid[iy:jy,ix:jx];xs=xs/self.scale+self.x0-x;ys=ys/self.scale+self.y0-y
        dx=X-x;dy=Y-y
        u=np.clip((xs*dx+ys*dy)/(dx*dx+dy*dy),0,1) if dx or dy else 0
        self.block[iy:jy,ix:jx] |= (xs-u*dx)**2+(ys-u*dy)**2 <= radius**2
    def cell(self,pos):
        return round((pos[0]-self.x0)*self.scale),round((pos[1]-self.y0)*self.scale)
    def mm(self,cell):
        return self.x0+cell[0]/self.scale,self.y0+cell[1]/self.scale
    def path(self,start,end):
        a=self.cell(start);b=self.cell(end)
        if self.block[a[1],a[0]] or self.block[b[1],b[0]]:
            return None
        moves=((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))
        def heuristic(x,y):
            dx,dy=abs(x-b[0]),abs(y-b[1])
            return 100*max(dx,dy)+41*min(dx,dy)
        pred={};best={a:0};queue=[(heuristic(*a),0,*a,-1)]
        while queue:
            _,cost,x,y,heading=heapq.heappop(queue)
            if (x,y)==b:break
            if cost!=best[x,y]:continue
            for i,(dx,dy) in enumerate(moves):
                u,v=x+dx,y+dy
                if not (0<=u<self.cols and 0<=v<self.rows) or self.block[v,u]:continue
                g=cost+(141 if dx and dy else 100)+(22 if heading not in (i,-1) else 0)
                if g>=best.get((u,v),1e15):continue
                best[u,v]=g;pred[u,v]=(x,y)
                heapq.heappush(queue,(g+1.08*heuristic(u,v),g,u,v,i))
        else:return None
        cells=[b]
        while cells[-1]!=a:cells.append(pred[cells[-1]])
        cells.reverse()
        corners=[a];prev=None
        for c,d in zip(cells,cells[1:]):
            step=(d[0]-c[0],d[1]-c[1])
            if prev is not None and step!=prev:corners.append(c)
            prev=step
        corners.append(b)
        return [start,*map(self.mm,corners),end]

def route(board,fps,ports):
    def pad(ref,p):return fps[ref].FindPadByNumber(str(p))
    def pos(p):return xy(p.GetPosition())
    top=pos(fps['J801'])[1]-3.30
    pairs=[]
    signal_layers=[k.In2_Cu,k.In3_Cu,k.In4_Cu,k.In5_Cu]
    anchor={}
    for p,layer in [(1,k.In3_Cu),(2,k.In1_Cu)]:
        host=pad('C1',p);end=pos(host);target=(end[0],end[1]-.95)
        trace(board,host.GetNet(),k.F_Cu,[end,target],.30);via(board,host.GetNet(),target)
        anchor[p]=target
    for i,(name,(x,gpios)) in enumerate(ports.items()):
        j=f'J{801+i}';u=f'U{801+i}';ci=f'C{801+2*i}';co=f'C{802+2*i}'
        def rel(dx,dy):return (x+dx,top+dy)
        def back(net,*points):trace(board,net,k.B_Cu,points,.27)
        n3=pad(u,1).GetNet();ng=pad(u,2).GetNet();no=pad(u,6).GetNet()
        a,b,c,d,e=[pos(pad(u,p)) for p in (1,2,3,5,6)]
        cin,cin_g=[pos(pad(ci,p)) for p in (1,2)]
        cout,cout_g=[pos(pad(co,p)) for p in (1,2)]
        back(n3,a,rel(-2.825,10.45),cin)
        back(n3,cin,rel(-3.325,9.65),rel(-2.225,8.55),c)
        back(n3,c,rel(-.60,8.55),rel(.35,9.50),d)
        back(no,e,rel(2.825,10.45),cout)
        back(no,cout,rel(3.325,8.40),rel(4.50,7.225),pos(pad(j,10)))
        pv=rel(-3.325,11.05);back(n3,cin,pv);via(board,n3,pv)
        pairs.append((n3,pv,anchor[1],.30,[k.In3_Cu,k.In4_Cu]))
        # All ground endpoints reach the same board ground. Keep the exposed returns close.
        ground_ends=[(b,rel(-1.1375,9.50)),(cin_g,rel(-4.875,10.85)),
                     (cout_g,rel(4.875,10.85)),(pos(pad(j,1)),rel(-4.5,6.70))]
        for src,v in ground_ends:
            back(ng,src,v);via(board,ng,v)
        gv=ground_ends[1][1]
        for _,q in (ground_ends[0],*ground_ends[2:]):pairs.append((ng,q,gv,.30,[k.In1_Cu]))
        pairs.append((ng,gv,anchor[2],.30,[k.In1_Cu]))
        for ix,gp in enumerate(gpios):
            sink=pad(j,2+ix)
            source=next(p for p in fps['U2'].Pads() if p.GetPinFunction().split('_')[0].split('/')[0]==f'GPIO{gp}')
            assert source.GetNetname()==sink.GetNetname()==f'EXP_GP{gp}'
            net=source.GetNet();s=pos(source);t=pos(sink)
            # Pre-escape west and east QFN banks inwards on alternate inner signal layers.
            digital=gp<40
            land=(114.5+.58*(gp%2) if digital else 122.2+.58*(gp%2),s[1])
            start=(116.5 if digital else 121.25,s[1])
            end=(t[0],top+(7.30 if gp==45 else 6.75))
            trace(board,net,k.F_Cu,[s,land],.16);via(board,net,land,.35,.18)
            trace(board,net,k.B_Cu,[t,end],.18);via(board,net,end)
            layer=signal_layers[(gp+(0 if digital else 2))%4]
            trace(board,net,layer,[land,start],.16)
            pairs.append((net,start,end,.18,[layer]))
    # Inputs and returns are routed first. The sixteen signal escapes then route through free copper.
    for net,start,end,width,layers in sorted(pairs,key=lambda item:item[3],reverse=True):
        for layer in layers:
            grid=RoutingGrid(board,net,layer,width,top)
            for pending,src,dst,w,reserved in pairs:
                if pending.GetNetname()!=net.GetNetname() and w==.18 and layer in reserved:
                    grid.segment(src,src,.78)
                    grid.segment(dst,dst,.66)
            points=grid.path(start,end)
            if points:
                trace(board,net,layer,points,width);break
        else:raise RuntimeError(f'No route for {net.GetNetname()} between {start} and {end}')
