"""Route the eight GPIOs and the protected supply branch on the existing 8-layer stack."""
import pcbnew as k

def vec(x,y):
    return k.VECTOR2I(k.FromMM(round(x,6)),k.FromMM(round(y,6)))

def route(board,fps,size):
    def pad(ref,n):
        return fps[ref].FindPadByNumber(str(n))
    def xy(p):
        v=p.GetPosition()
        return v.x/1e6,v.y/1e6
    def path(net,layer,vertices,width=.20):
        for a,b in zip(vertices,vertices[1:]):
            if vec(*a)==vec(*b):continue
            tr=k.PCB_TRACK(board);tr.SetStart(vec(*a));tr.SetEnd(vec(*b));tr.SetLayer(layer)
            tr.SetWidth(k.FromMM(width));tr.SetNet(net);board.Add(tr)
    def via(net,position,diameter=.50,drill=.25):
        v=k.PCB_VIA(board);v.SetPosition(vec(*position));v.SetViaType(k.VIATYPE_THROUGH)
        v.SetWidth(k.FromMM(diameter));v.SetDrill(k.FromMM(drill));v.SetNet(net)
        v.SetFrontTentingMode(k.TENTING_MODE_TENTED);v.SetBackTentingMode(k.TENTING_MODE_TENTED);board.Add(v)
    top=xy(fps['J801'])[1]-3.30
    for index,diepin in enumerate([49,52,53,54,55,56,57,58]):
        source=pad('U2',diepin);sink=pad('J801',2+index)
        net=source.GetNet()
        assert source.GetNetname()==sink.GetNetname()==f'EXP_GP{40+index}'
        a=xy(source);b=xy(sink)
        u=(122.20+.58*(index%2),a[1]);v=(b[0],top+7.4)
        path(net,k.F_Cu,[a,u],.16);via(net,u,.35,.18)
        path(net,k.B_Cu,[b,v]);via(net,v)
        lane=115+index*.65
        turn=(121.3,u[1]);bend=(lane,u[1]-(turn[0]-lane))
        approach=(lane,v[1]+2+v[0]-lane)
        path(net,(k.In2_Cu,k.In5_Cu)[index%2],[u,turn,bend,approach,(v[0],v[1]+2),v],.18)
    # Short-circuit protection is entirely in hardware. Keep the capacitor loops local.
    n3=pad('U801',1).GetNet();ng=pad('U801',2).GetNet();no=pad('U801',6).GetNet()
    def back(net,*pairs):
        path(net,k.B_Cu,pairs,.27)
    def rel(x,y):
        return x,top+y
    a,b,c,d,e=[xy(pad('U801',p)) for p in (1,2,3,5,6)]
    cin=xy(pad('C801',1));cing=xy(pad('C801',2))
    cout=xy(pad('C802',1));coutg=xy(pad('C802',2))
    back(n3,a,(a[0],cin[1]-.3625),cin)
    back(n3,a,rel(112.65,4.95),rel(112.10,4.4),rel(112.10,3.4),rel(112.45,3.05),c)
    back(n3,c,rel(114.35,3.05),rel(115.30,4.00),d)
    back(no,e,rel(116.725,6.04),cout)
    ten=xy(pad('J801',10));one=xy(pad('J801',1))
    back(no,cout,rel(118.175,9.65),rel(128.9,9.65),rel(129.5,9.05),ten)
    # Bring each ground to the nearby internal ground branch, avoiding a track across GPIO tails.
    ground_points=[(b,rel(113.45,4.0)),(cing,rel(115.275,7.15)),(coutg,rel(118.60,8.2)),(one,rel(120.5,6.75))]
    for src,end in ground_points:
        back(ng,src,end);via(ng,end,.44,.20)
    ground_layer=k.In1_Cu
    for (_,p),(_,q) in zip(ground_points,ground_points[1:]):
        path(ng,ground_layer,[p,(q[0],p[1]+min(abs(q[0]-p[0]),q[1]-p[1]) if q[1]>=p[1] else q[1]),q],.30)
    supply_via=rel(113,7.15)
    back(n3,cin,supply_via);via(n3,supply_via)
    for net,railpin,start,layer in [(n3,1,supply_via,k.In3_Cu),(ng,2,ground_points[2][1],ground_layer)]:
        end=xy(pad('C1',railpin))
        # Take power upstream from the system 3V3 and GND at the host bypass.
        target=(end[0],end[1]-.95)
        path(net,k.F_Cu,[end,target],.30);via(net,target)
        bend=(start[0],target[1]-abs(target[0]-start[0]))
        path(net,layer,[start,bend,target],.30)
