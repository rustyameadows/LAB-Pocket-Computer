"""Draw the three layouts at 1:1 from the R4 keypad data. Requires ReportLab."""
from pathlib import Path
import json
import sys
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

repo, out = map(Path, sys.argv[1:3])
out.mkdir(parents=True, exist_ok=True)
host = repo / 'hardware/rev-4/main-40-solid-posts-r4'
parts = json.loads((host/'validation/physical-placement-r4.json').read_text())
panel = json.loads((repo/'hardware/rev-4/s31-r5/source/panel-envelopes-r5.json').read_text())['40']
width, height = 80, 163.765
left, top = 61, 192-height
active = panel['active']
glass_x = (width-panel['width'])/2
glass_y = 70.31-top-panel['height']/2
screen_x, screen_y = glass_x+panel['active_left'], glass_y+panel['active_top']
led_w = 1.10
cap_dia = 10.0
old = [[tuple(parts[f'SW{1+5*r+c}']['xy']) for c in range(5)] for r in range(4)]
current = [[(x-left, y-top) for x,y in row] for row in old]
for i in range(20):
    x,y = old[i//5][i%5]
    lx,ly = parts[f'LED{13+i}']['xy']
    assert abs(x-lx)<1e-5 and abs(y-ly-4.17)<1e-5
x6 = (active-cap_dia)/5
pitch_y = 14.2
mid_y = (current[0][0][1]+current[-1][0][1])/2
def compact(xs):
    return [[(x, mid_y+(r-1.5)*pitch_y) for x in xs] for r in range(4)]
tight = compact([point[0] for point in current[0]])
six = compact([screen_x+cap_dia/2+c*x6 for c in range(6)])
assert abs(six[0][0][0]-cap_dia/2-screen_x)<1e-6
assert abs(six[0][-1][0]+cap_dia/2-screen_x-active)<1e-6
assert abs((old[1][0][1]-old[0][0][1])-17)<1e-6
assert abs((old[0][1][0]-old[0][0][0])-13.5)<1e-6
# Inspect the keypad's new courtyards against the front-side R4 footprint bounds.
switch_half = (3.275,5.875)
other = {k:p['bounds'] for k,p in parts.items() if not p['rear'] and k not in
         {*(f'SW{i}' for i in range(1,21)),*(f'LED{i}' for i in range(13,33))}}
for grid in (tight,six):
    for row in grid:
        for x,y in row:
            assert 0<x-switch_half[0]<x+switch_half[0]<width
            assert 0<y-switch_half[1]<y+switch_half[1]<height
            for ref,(l,t,r,b) in other.items():
                assert not (x+left+switch_half[0]>l and x+left-switch_half[0]<r and
                            y+top+switch_half[1]>t and y+top-switch_half[1]<b), ref

for font, filename in [('reg','Lato-Regular.ttf'),('bold','Lato-Heavy.ttf')]:
    pdfmetrics.registerFont(TTFont(font,'/usr/share/fonts/truetype/lato/'+filename))
PW, PH = landscape(letter)
p = canvas.Canvas(str(out/'LAB-40-keypad-spacing-actual-size-r2.pdf'), pagesize=(PW,PH))
p.setTitle('LAB Pocket • Keypad spacing and interchangeable controls')
ink='#202d2c'; muted='#526360'; linecolor='#aab5b2'; coral='#ed8790'
gold='#e7b653'; guide='#a15f13'; paper='#ffffff'; pcb='#e9eeeb'; silver='#d1d9d6'
dark='#344742'; teal='#346557'; light='#d7e1dd'; edge='#778681'
def color(c): return colors.HexColor(c)
def style(fill,stroke,lw):
    if fill: p.setFillColor(color(fill))
    if stroke: p.setStrokeColor(color(stroke))
    p.setLineWidth(lw*mm)
def box(x,y,w,h,rad,fill,stroke=None,lw=.2):
    style(fill,stroke,lw); p.roundRect(x*mm,PH-(y+h)*mm,w*mm,h*mm,rad*mm,fill=bool(fill),stroke=bool(stroke))
def circle(x,y,r,fill,stroke=None,lw=.2):
    style(fill,stroke,lw); p.circle(x*mm,PH-y*mm,r*mm,fill=bool(fill),stroke=bool(stroke))
def text(x,y,s,size=9,fill=ink,face='reg',align='left'):
    p.setFillColor(color(fill)); p.setFont(face,size)
    {'left':p.drawString,'center':p.drawCentredString,'right':p.drawRightString}[align](x*mm,PH-y*mm,s)
def ln(x,y,xx,yy,col=edge,lw=.2,dashes=()):
    style(None,col,lw); p.setDash([d*mm for d in dashes]); p.line(x*mm,PH-y*mm,xx*mm,PH-yy*mm); p.setDash([])
def rule(y): ln(9,y,270,y,linecolor,.18)
def label(x,y,s): text(x,y,s,9.5,ink,'bold')
def polygon(coords,fill,stroke=None,lw=.2):
    path=p.beginPath()
    for i,(x,y) in enumerate(coords):
        (path.moveTo if i==0 else path.lineTo)(x*mm,PH-y*mm)
    path.close(); style(fill,stroke,lw);p.drawPath(path,fill=bool(fill),stroke=bool(stroke))
def heading(name,sub):
    text(9,12,name,21,ink,'bold');text(270,11.8,'LAB Pocket   /   4-inch R4',10,muted,'bold','right')
    text(9,19,sub,10,muted);rule(22.5)
def ruler():
    for x in [244.6,270]: ln(x,207.2,x,209.8,ink,.24)
    ln(244.6,208.5,270,208.5,ink,.24);text(257.3,205.8,'1 inch',7.5,muted,align='center')
def one_key(x,y,n,highlight=False):
    for dx in [-2.25,2.25]:
        for dy in [-4.55,4.55]:
            box(x+dx-1.05,y+dy-.7,2.1,1.4,.12,'#c6d1cd','#788780',.11)
    box(x-3,y-3,6,6,.55,'#c8d1cf','#4a5854',.21)
    circle(x,y,1.76,coral if highlight else '#61706c','#34443f',.18)
    for dx in [-2.2,2.2]:
        for dy in [-2.2,2.2]: circle(x+dx,y+dy,.22,'#85938e')
    box(x-.55,y-4.17-.55,1.1,1.1,.09,gold,'#845d23',.13)
    text(x,y+5.20,f'{n:02}',3.9,ink,'bold','center')
def base(ox,oy,case=False):
    if case: box(ox-4.2,oy-3.8,88.4,height+7.6,5.2,'#e4e9e8',edge,.30)
    box(ox,oy,width,height,2,pcb,edge,.31)
    box(ox+glass_x,oy+glass_y,panel['width'],panel['height'],.6,'#4f5957','#262f2d',.27)
    box(ox+screen_x,oy+screen_y,active,active,.13,'#f7f8f5',None)
def switches(ox,oy,grid,hi=()):
    ncol=len(grid[0])
    for r,row in enumerate(grid):
        for c,(x,y) in enumerate(row):
            n=1+r*ncol+c;one_key(ox+x,oy+y,n,n in hi)
def plain_cap(x,y):
    # Draw both rings inside the nominal 10 mm diameter.
    circle(x,y,cap_dia/2,'#98525b')
    circle(x,y,cap_dia/2-.13,coral)
    circle(x,y,4.70,None,'#f6b3b9',.13)
def face_buttons(ox,oy,grid):
    for row in grid:
        for x,y in row: plain_cap(ox+x,oy+y)
def guides(ox,oy,grid):
    first_y, last_y = grid[0][0][1], grid[-1][0][1]
    for sx, sign, outer in [(screen_x,1,grid[0][0][0]-5), (screen_x+active,-1,grid[0][-1][0]+5)]:
        ln(ox+sx,oy+screen_y+active,ox+sx,oy+last_y+1.5,guide,.21,(1.25,.81))
        if abs(sx-outer)>.01:
            ln(ox+sx,oy+first_y,ox+outer,oy+first_y,guide,.18)
        else:
            for row in grid:
                yy=oy+row[0][1]
                ln(ox+sx,yy,ox+sx-sign*1.25,yy,guide,.24)
def screen_dim(ox,oy):
    y=oy+screen_y+active-4.3
    for x in [screen_x,screen_x+active]:
        ln(ox+x,y-1,ox+x,y+1,guide,.18)
    ln(ox+screen_x,y,ox+24,y,guide,.18);ln(ox+56,y,ox+screen_x+active,y,guide,.18)
    text(ox+40,y+.76,'71.93 mm active',7.7,guide,'bold','center')
titles=['Current five','Five, tighter rows','Six, outer edges aligned']
subtitles=['20 keys   /   13.50 × 17.00 mm','20 keys   /   13.50 × 14.20 mm','24 keys   /   12.39 × 14.20 mm']
origins=(9.7,99.7,189.7)
heading('Keypad spacing','Print at 100% for actual size. Dashed guides extend the lit screen edges. All three use the same 10 mm coral button tops.')
for x,g,t,sub in zip(origins,[current,tight,six],titles,subtitles):
    text(x,29.3,t,13.2,ink,'bold');text(x,34.3,sub,8.4,muted)
    base(x,37);screen_dim(x,37);face_buttons(x,37,g);guides(x,37,g)
text(9,209,'US Letter  ·  Print at 100% to compare thumb reach. Dimensions give horizontal × vertical center spacing.',8.2,muted)
ruler();p.showPage()
heading('One switch grid, two faceplates','Both faceplates use the same 24 switch locations. Coral marks the finger controls. The four dark arrows form one rocking cap.')
page2_titles=['Under the D-pad','Game faceplate','Calculator faceplate']
page2_sub=['Six-column board   /   four plungers','One rocker   /   four action buttons','One cap per switch   /   24 keys']
directions=(2,7,9,14)
def dpad(x,y,px,py):
    # Smooth the corners of a single plus-shaped rocker with quadratic segments.
    a=4.2
    pts=[(-a,-py-a),(a,-py-a),(a,-a),(px+a,-a),(px+a,a),(a,a),
         (a,py+a),(-a,py+a),(-a,a),(-px-a,a),(-px-a,-a),(-a,-a)]
    rr=1.55
    def offset(pt,neighbor):
        dx=neighbor[0]-pt[0]; dy=neighbor[1]-pt[1]
        return (pt[0]+rr*dx/(abs(dx)+abs(dy)),pt[1]+rr*dy/(abs(dx)+abs(dy)))
    def coord(q):return ((q[0]+x)*mm,PH-(q[1]+y)*mm)
    path=p.beginPath()
    for i,pt in enumerate(pts):
        a0=offset(pt,pts[i-1]);a1=offset(pt,pts[(i+1)%len(pts)])
        (path.moveTo if i==0 else path.lineTo)(*coord(a0))
        cp1=tuple(a0[j]/3+2*pt[j]/3 for j in (0,1))
        cp2=tuple(a1[j]/3+2*pt[j]/3 for j in (0,1))
        path.curveTo(*coord(cp1),*coord(cp2),*coord(a1))
    path.close();style(coral,'#904955',.35);p.drawPath(path,fill=1,stroke=1)
    for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
        cx,cy=x+dx*px,y+dy*py
        polygon([(cx+dx*1.5,cy+dy*1.5),(cx-dx*1.1+dy*1.2,cy-dy*1.1-dx*1.2),
                 (cx-dx*1.1-dy*1.2,cy-dy*1.1+dx*1.2)],'#603944')
def cap(x,y,s):
    circle(x,y,5.32,'#bec8c4','#889792',.12);circle(x,y,5,coral,'#924e5a',.22)
    circle(x,y,4.69,None,'#f2b0b4',.15);text(x,y+1.12,s,8.8,'#492e35','bold','center')
def deck(n,x,oy):
    base(x,oy,case=n!=0)
    if n==0:
        switches(x,oy,six,hi=directions)
        X,Y=six[1][1];X+=x;Y+=oy
        # Dashed cross axes stop short of each switch to keep the contact locations legible.
        for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
            ln(X+dx*4.0,Y+dy*6.0,X+dx*(x6-4.0),Y+dy*(pitch_y-6.0),guide,.26,(.75,.55))
        circle(X,Y,2.04,None,guide,.35)
    elif n==1:
        cx,cy=six[1][1];dpad(x+cx,oy+cy,x6,pitch_y)
        for r,c,s in [(0,4,'Y'),(1,3,'X'),(1,5,'B'),(2,4,'A'),(3,2,'−'),(3,3,'+')]:
            xx,yy=six[r][c];cap(x+xx,oy+yy,s)
    else:
        keys=(('7','8','9','÷','(',')'),('4','5','6','×','√','x²'),('1','2','3','−','%','CE'),('0','.','±','+','=','AC'))
        for r,row in enumerate(six):
            for c,(xx,yy) in enumerate(row):cap(x+xx,oy+yy,keys[r][c])
for i,(x,t,sub) in enumerate(zip(origins,page2_titles,page2_sub)):
    text(x,36,t,14,ink,'bold');text(x,42,sub,8.6,muted)
    p.saveState();cl=p.beginPath();cl.rect(0,PH-155*mm,PW,(155-49)*mm);p.clipPath(cl,stroke=0)
    deck(i,x,-16);p.restoreState()
notes=[
    ('Four switches under one rocker',['Up 02   ·   Left 07   ·   Right 09   ·   Down 14','The rocker bridges 08. A fixed center pivot','and a hollow underside keep 08 unloaded.']),
    ('Directional spacing',['Opposite switch centers are 24.77 mm apart','horizontally and 28.40 mm vertically.','Rocker travel and diagonal presses need a fit test.']),
    ('Allow space below the key tops',['There is 2.39 mm between adjacent 10 mm tops.','The current 12.16 mm retaining flanges would','have just 0.23 mm between them side to side.'])]
for x,(t,lines) in zip(origins,notes):
    ln(x,157,x+80,157,linecolor,.22);label(x,165,t)
    for j,s in enumerate(lines):text(x,172+5*j,s,8.8,muted)
text(9,204.5,'Key numbers are row-major positions in the proposed 6 × 4 map. Faceplate outlines are conceptual.',9,muted)
text(9,209.5,'US Letter  ·  Print at 100%.',8.3,muted);ruler();p.showPage();p.save()
metrics={'units':'mm','active_width':active,'led_body_width':led_w,'button_diameter':cap_dia,'cap_outer_edge_inset_current':round((active-54-cap_dia)/2,4),'cap_outer_edge_inset_six':0,
         'six_pitch_x':round(x6,4),'compact_pitch_y':pitch_y,'center_span_xy':{'current':[27,34],'compact_five':[27,28.4],'six':[round(2*x6,4),28.4]},
         'six_switch_courtyard_to_side_edge':round(six[0][0][0]-switch_half[0],3),
         'six_row_courtyard_gap':round(pitch_y-2*switch_half[1],3),'six_cap_edge_to_board_edge':round(six[0][0][0]-cap_dia/2,3),
         'six_cap_to_cap_gap':round(x6-cap_dia,3),'six_retaining_flange_to_flange':round(x6-12.16,3),'dpad_positions':{'up':2,'left':7,'right':9,'down':14,'clear_center':8},
         'coordinate_system':'Top-left PCB origin, x right, y down','six_switch_centers':[[[round(x,4),round(y,4)] for x,y in row] for row in six]}
(out/'LAB-40-keypad-spacing-measures-r2.json').write_text(json.dumps(metrics,indent=2)+'\n')
