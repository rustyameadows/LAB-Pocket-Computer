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

repo, dock_json, out = map(Path, sys.argv[1:4])
lands = json.loads(dock_json.read_text())["contacts"]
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
def five_rows(xs, pitch=13.5):
    return [[(x, mid_y+(row-2)*pitch) for x in xs] for row in range(5)]
five5 = five_rows([x for x,y in current[0]])
six5 = five_rows([x for x,y in six[0]])
for grid in (tight,six,five5,six5):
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
p = canvas.Canvas(str(out/'LAB-40-keypad-options-and-faceplates-r3.pdf'), pagesize=(PW,PH))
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
            box(x+dx-.7,y+dy-1.05,1.4,2.1,.12,'#c6d1cd','#788780',.11)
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
origins=(9.7,99.7,189.7)
glass_bottom=glass_y+panel['height']
assert abs((glass_bottom+height)/2-mid_y)<1e-5

def dock_lands(ox,oy):
    for land in lands:
        x=width/2+land['x']-land['width']/2
        y=height-land['h']-land['height']/2
        box(ox+x,oy+y,land['width'],land['height'],land['r'],'#cbaf71','#8d794e',.12)

def copper_dock_gap(grid):
    # Native SW1 pad boxes, rotated into the R4 board axes. Both XY intervals
    # must overlap to report a copper clash. Use V4 land bounding boxes conservatively.
    from math import hypot
    bridges=[]
    for r,row in enumerate(grid):
        for c,(x,y) in enumerate(row):
            for dx in (-2.25,2.25):
                for dy in (-4.55,4.55):
                    for land in lands:
                        X,Y=40+land['x'],height-land['h']
                        gapx=abs(x+dx-X)-.7-land['width']/2
                        gapy=abs(y+dy-Y)-1.05-land['height']/2
                        bridges.append((hypot(max(gapx,0),max(gapy,0)),land['net'],1+r*len(row)+c))
    return min(bridges)

def gaps(grid):
    return (grid[0][0][1]-5-glass_bottom,height-grid[-1][0][1]-5)
for g in (current,tight,six,five5,six5):
    a,b=gaps(g);assert abs(a-b)<.00001
assert abs(copper_dock_gap(six5)[0]-1.25)<1e-5
assert abs(copper_dock_gap(five5)[0]-1.25)<1e-5
stretched=five_rows([x for x,y in six[0]],14.2)
assert copper_dock_gap(stretched)[0]==0

def arrows_for_grid(grid):
    row=2 if len(grid)==5 else 1
    cols=len(grid[0])
    return row, tuple(r*cols+c+1 for r,c in ((row-1,1),(row,0),(row,2),(row+1,1)))

def mapped_switches(ox,oy,grid):
    row,keys=arrows_for_grid(grid)
    switches(ox,oy,grid,hi=keys)
    X,Y=grid[row][1];X+=ox;Y+=oy
    py=grid[1][0][1]-grid[0][0][1];px=grid[0][1][0]-grid[0][0][0]
    for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
        ln(X+dx*4,Y+dy*6,X+dx*(px-4),Y+dy*(py-6),guide,.26,(.75,.55))
    circle(X,Y,2.04,None,guide,.35)

def controls(ox,oy,grid,mode):
    row,_=arrows_for_grid(grid)
    py=grid[1][0][1]-grid[0][0][1];px=grid[0][1][0]-grid[0][0][0]
    if mode=='game':
        cx,cy=grid[row][1];dpad(ox+cx,oy+cy,px,py)
        actions=[(row-1,4,'Y'),(row,3,'X'),(row,5,'B'),(row+1,4,'A'),
                 (-1,2,'−'),(-1,3,'+')]
        if len(grid)==5:actions.extend([(0,1,'L'),(0,4,'R')])
        for r,c,s in actions:
            x,y=grid[r][c];cap(ox+x,oy+y,s)
    else:
        keys=[('7','8','9','÷','(',')'),('4','5','6','×','√','x²'),('1','2','3','−','%','CE'),('0','.','±','+','=','AC')]
        if len(grid)==5:keys.insert(0,('MC','MR','M−','M+','π','1/x'))
        for row,legs in zip(grid,keys):
            for (x,y),s in zip(row,legs):cap(ox+x,oy+y,s)

def study_panel(ox,oy,grid,mode):
    base(ox,oy,case=mode in ('game','calc'))
    if mode=='grid':
        screen_dim(ox,oy);face_buttons(ox,oy,grid);guides(ox,oy,grid)
    elif mode=='switch': mapped_switches(ox,oy,grid)
    else:controls(ox,oy,grid,mode)
    if mode in ('grid','switch'):dock_lands(ox,oy)
def columns(panels,full=False):
    for x,(title,sub,g,mode) in zip(origins,panels):
        text(x,29.3,title,13.2,ink,'bold');text(x,34.3,sub,8.15,muted)
        if full:study_panel(x,37,g,mode)
        else:
            p.saveState();cl=p.beginPath();cl.rect(0,PH-143*mm,PW,(143-39)*mm);p.clipPath(cl,stroke=0)
            study_panel(x,-26,g,mode);p.restoreState()
def column_notes(notes):
    for x,(title,lines) in zip(origins,notes):
        ln(x,148,x+80,148,linecolor,.22);label(x,155,title)
        for j,s in enumerate(lines):text(x,162+5.3*j,s,8.9,muted)
def bottom(s):
    text(9,208.5,s,8.15,muted);ruler();p.showPage()

heading('Four rows or five?','Gold guides track the edges of the lit screen. The six-column layouts meet those guides at the outside edges of the 10 mm button tops.')
columns([('Current 5 × 4','20 keys   /   13.50 × 17.00 mm',current,'grid'),
         ('Aligned 6 × 4','24 keys   /   12.39 × 14.20 mm',six,'grid'),
         ('Centered 6 × 5','30 keys   /   12.39 × 13.50 mm',six5,'grid')],True)
bottom('Actual size  ·  Print at 100%. Pitch is horizontal × vertical. Gold lands at the bottom show the V4 dock interface.')

heading('Row spacing and D-pad placement','Each keypad is centered in the area between the glass and the bottom edge. The highlighted switches are the four game inputs.')
columns([('Compact 5 × 4','20 keys   /   13.50 × 14.20 mm',tight,'grid'),
         ('Centered 5 × 5','25 keys   /   13.50 × 13.50 mm',five5,'grid'),
         ('Inside the 6 × 5 rocker','30 switches   /   one LED above each',six5,'switch')])
column_notes([('The smallest layout change',['Keep five keys across and shorten the rows.','The four direction contacts span 27 × 28.4 mm.','The cap edges sit 3.97 mm inside the screen.']),
              ('A square pitch and a center key',['The direction contacts span 27 × 27 mm.','The middle switch falls on the device centerline.','Five rows give 9.10 mm above and below the caps.']),
              ('Four plungers, one center relief',['Up 08   ·   Left 13   ·   Right 15   ·   Down 20','The center pivot is supported by the faceplate.','Its underside clears switch 14.'])])
text(9,187,'Dock fit on the five-row grids',10,ink,'bold')
text(9,193,'At 13.50 mm row pitch, the closest bottom switch land has 1.25 mm of planar clearance to a fixed dock land.',9.1,muted)
text(9,198,'At 14.20 mm the centered 6 × 5 puts switch copper into the dock land area. This is why the five-row options are slightly tighter.',9.1,muted)
bottom('Actual size  ·  Print at 100%. Faceplate travel, case guides and physical docking still need a fit test.')

heading('What the extra row buys','The game controls use the same six columns as the calculator. The five-row layout puts the D-pad and action diamond on the keypad midline.')
columns([('Game  /  6 × 4','One rocker, four action buttons, two menu buttons',six,'game'),
         ('Game  /  6 × 5','Add a function row above the main controls',six5,'game'),
         ('Calculator  /  6 × 5','A dedicated memory row above the number keys',six5,'calc')])
column_notes([('Four rows',['The rocker occupies rows 1–3. The last row','holds the menu pair. The rocker pivot sits','7.10 mm above the keypad midpoint.']),
              ('Five rows',['The rocker occupies rows 2–4 with L/R above','and the menu pair below. Its four contacts','span 24.77 mm across and 27.00 mm down.']),
              ('Thirty individually assignable keys',['The lower four rows keep the keypad layout.','The six new positions become a function row.','The cap-to-cap gap is 2.39 mm across.'])])
text(9,187,'Case detail',10,ink,'bold')
text(9,193,'The current 12.16 mm retaining flanges have only 0.23 mm between neighbors across six columns. Prototype narrower shoulders and guides.',9.1,muted)
bottom('Actual size  ·  Print at 100%. Faceplates are design studies. The approved rear-left haptic placement carries forward.')

p.save()

# Reuse the same geometry at a common scale on a compact eight-view gallery.
# A separate single-page canvas is a render intermediate for the in-chat preview.
p=canvas.Canvas(str(out/'gallery-r3.tmp.pdf'),pagesize=(392*mm,277*mm))
PW,PH=392*mm,277*mm
text(8,11.7,'Pocket keypad  /  four and five rows',23,ink,'bold')
text(8,18.5,'All views use the same scale. Dashed lines extend the lit screen edges to the keypad. The coral tops are 10 mm across.',10.5,muted)
ln(8,22,384,22,linecolor,.22)
items=[
 ('Current 5 × 4','13.50 × 17.00 mm',current,'grid'),('Compact 5 × 4','13.50 × 14.20 mm',tight,'grid'),
 ('Aligned 6 × 4','12.39 × 14.20 mm',six,'grid'),('Centered 5 × 5','13.50 × 13.50 mm',five5,'grid'),
 ('Centered 6 × 5','12.39 × 13.50 mm',six5,'grid'),('Under the rocker','08 up  ·  13 left  ·  15 right  ·  20 down',six5,'switch'),
 ('Game faceplate','L/R above  ·  menu pair below',six5,'game'),('Calculator faceplate','Six new function keys above the digits',six5,'calc')]
for i,(title,subtitle,g,mode) in enumerate(items):
    row,col=divmod(i,4)
    x=11.5+96.2*col
    top_gallery=31+125*row
    text(x,top_gallery,title,14,ink,'bold');text(x,top_gallery+5.6,subtitle,9,muted)
    y0=top_gallery+10
    p.saveState()
    clip=p.beginPath();clip.rect((x-4.45)*mm,PH-(y0+100)*mm,88.9*mm,100*mm);p.clipPath(clip,stroke=0)
    study_panel(x,y0-69,g,mode)
    p.restoreState()
p.save()
projected_maps={name:{'count':len(g)*len(g[0]),'padding_above_below':list(map(lambda v:round(v,4),gaps(g))),
                      'minimum_switch_to_dock_copper_box_mm':round(copper_dock_gap(g)[0],4),
                      'first_last_switch_center_x':[round(g[0][0][0],4),round(g[0][-1][0],4)],
                      'row_centers_from_pcb_top':[round(row[0][1],4) for row in g]}
                for name,g in [('current5x4',current),('compact5x4',tight),('aligned6x4',six),('centered5x5',five5),('centered6x5',six5)]}
metrics={'units':'mm','active_screen_edges_from_left':[screen_x,screen_x+active],
         'glass_lower_edge_from_top':round(glass_bottom,4),'board_height':height,'keypad_center_from_top':round(mid_y,4),
         'fixed_v4_dock_lands':[{k:d[k] for k in ('net','x','h','width','height')} for d in lands],
         'minimum_switch_copper_clearance_through_all_positions':projected_maps,'button_diameter':cap_dia,
         'six_cap_flange_gap':round(x6-12.16,3),'centered_six_by_five_dpad':{'up':8,'left':13,'right':15,'down':20,'relieved_center':14},
         'centered_six_by_five_rejected_14.2_row_pitch_copper_box_clearance':copper_dock_gap(stretched)[0],
         'check_scope':'Planar bounds of switch lands, stationary V4 dock contact lands and front component courtyards. Proposed faces are untested.'}
(out/'LAB-40-keypad-layout-measurements-r3.json').write_text(json.dumps(metrics,indent=2)+'\n')

# Give the PDF the same at-a-glance plate as the chat handoff, followed by three
# full-scale letter sheets. Scale only the gallery page.
from io import BytesIO
from pypdf import PdfReader, PdfWriter, Transformation
detail_path=out/'LAB-40-keypad-options-and-faceplates-r3.pdf'
gallery_pdf=out/'gallery-r3.tmp.pdf'
source=PdfReader(str(gallery_pdf)).pages[0]
writer=PdfWriter()
cover=writer.add_blank_page(width=landscape(letter)[0],height=landscape(letter)[1])
scale=float(cover.mediabox.width)/float(source.mediabox.width)
offset=(float(cover.mediabox.height)-float(source.mediabox.height)*scale)/2
cover.merge_transformed_page(source,Transformation().scale(scale).translate(0,offset))
writer.append(PdfReader(BytesIO(detail_path.read_bytes())))
writer.add_metadata({'/Title':'LAB Pocket | Keypad options and faceplates, R3'})
with detail_path.open('wb') as report:
    writer.write(report)
