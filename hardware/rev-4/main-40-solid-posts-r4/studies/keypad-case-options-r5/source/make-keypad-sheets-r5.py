"""Build individual, full-size letter sheets. Run with the hardware repo, V4 interface JSON, and output directory."""
import json
import math
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

REPO, DOCK, OUT = map(Path, sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
R4 = REPO / 'hardware/rev-4/main-40-solid-posts-r4'
positions = json.loads((R4 / 'validation/physical-placement-r4.json').read_text())
panel = json.loads((REPO / 'hardware/rev-4/s31-r5/source/panel-envelopes-r5.json').read_text())['40']
lands = json.loads(DOCK.read_text())['contacts']
W, H = 80.0, 163.765
CAP = 10.0
glass_left = (W-panel['width'])/2
glass_top = 70.31-(192-H)-panel['height']/2
glass_bottom = glass_top+panel['height']
active_left = glass_left+panel['active_left']
active_top = glass_top+panel['active_top']
mid_y = (glass_bottom + H)/2
measured_pitch = positions['SW2']['xy'][0]-positions['SW1']['xy'][0]
aligned_pitch = (panel['active']-CAP)/5
current_y_pitch = positions['SW6']['xy'][1]-positions['SW1']['xy'][1]
assert abs(current_y_pitch-17)<1e-6

for style, filename in [('Body','Lato-Regular.ttf'),('Head','Lato-Heavy.ttf')]:
    pdfmetrics.registerFont(TTFont(style,'/usr/share/fonts/truetype/lato/'+filename))

INK='#233431'; MUTED='#52645e'; LINE='#c2ccc7'; PCB='#edf1ee'; METAL='#74857d'
CORAL='#ed8991'; CAP_EDGE='#97545c'; CAP_LIGHT='#f4b0b6'; GOLD='#c7a66a'; GUIDE='#9e6c27'

def gap_to_dock(grid):
    # Signed 2D distance between two axis-aligned rounded rectangles via their Minkowski sum.
    # Native R4 switch copper is 1.40 x 2.10 mm after rotation, with a 0.25 mm radius.
    distances=[]
    for row in grid:
        for x,y in row:
            for dx in (-2.25,2.25):
                for dy in (-4.55,4.55):
                    for land in lands:
                        radii=.25+land['r']
                        a=abs(x+dx-(W/2+land['x']))-(.70+land['width']/2-radii)
                        b=abs(y+dy-(H-land['h']))-(1.05+land['height']/2-radii)
                        distances.append(math.hypot(max(a,0),max(b,0))+min(max(a,b),0)-radii)
    return min(distances)

class Sheet:
    """Top-left page coordinates in millimetres, type sizes in points."""
    def __init__(self,path):
        self.p=canvas.Canvas(str(path), pagesize=letter, invariant=1)
        self.p.setTitle(path.stem)
        self.p.setAuthor('LAB Pocket Computer')
    def text(self,x,y,value,size=10,face='Body',color=INK,align='left'):
        self.p.setFont(face,size)
        self.p.setFillColor(HexColor(color))
        draw={'left':self.p.drawString,'right':self.p.drawRightString,'center':self.p.drawCentredString}[align]
        draw(x*mm,letter[1]-y*mm,value)
    def line(self,x,y,X,Y,color,lw=.23,dashed=False):
        self.p.setLineWidth(lw*mm);self.p.setStrokeColor(HexColor(color))
        self.p.setDash([1.0*mm,.85*mm] if dashed else [])
        self.p.line(x*mm,letter[1]-y*mm,X*mm,letter[1]-Y*mm);self.p.setDash([])
    def rect(self,x,y,w,h,r,fill,stroke=None,lw=.22):
        self.p.setFillColor(HexColor(fill));self.p.setLineWidth(lw*mm)
        if stroke:self.p.setStrokeColor(HexColor(stroke))
        self.p.roundRect(x*mm,letter[1]-(y+h)*mm,w*mm,h*mm,r*mm,fill=1,stroke=bool(stroke))
    def dot(self,x,y,r,fill):
        self.p.setFillColor(HexColor(fill));self.p.circle(x*mm,letter[1]-y*mm,r*mm,fill=1,stroke=0)
    def polygon(self,points,fill):
        path=self.p.beginPath()
        for i,(x,y) in enumerate(points):
            (path.moveTo if i==0 else path.lineTo)(x*mm,letter[1]-y*mm)
        path.close();self.p.setFillColor(HexColor(fill));self.p.drawPath(path,fill=1,stroke=0)
    def button(self,x,y,legend=''):
        self.dot(x,y,5,CAP_EDGE);self.dot(x,y,4.87,CAP_LIGHT);self.dot(x,y,4.66,CORAL)
        if legend:self.text(x,y+1.16,legend,10,'Head','#53343b','center')
    def rocker(self,x,y,px,py):
        # A single rounded cross; each of the four tips bears on a distinct switch.
        a=4.05; t=1.55
        corners=[(-a,-py-a),(a,-py-a),(a,-a),(px+a,-a),(px+a,a),(a,a),
                 (a,py+a),(-a,py+a),(-a,a),(-px-a,a),(-px-a,-a),(-a,-a)]
        def trim(pt,neighbor):
            dx,dy=neighbor[0]-pt[0],neighbor[1]-pt[1]
            length=math.hypot(dx,dy)
            return (pt[0]+t*dx/length,pt[1]+t*dy/length)
        def paper(q):return ((x+q[0])*mm,letter[1]-(y+q[1])*mm)
        path=self.p.beginPath()
        for i,pt in enumerate(corners):
            before=trim(pt,corners[i-1]);after=trim(pt,corners[(i+1)%len(corners)])
            (path.moveTo if i==0 else path.lineTo)(*paper(before))
            first=tuple((b+2*z)/3 for b,z in zip(before,pt))
            last=tuple((b+2*z)/3 for b,z in zip(after,pt))
            path.curveTo(*paper(first),*paper(last),*paper(after))
        path.close();self.p.setLineWidth(.25*mm);self.p.setStrokeColor(HexColor(CAP_EDGE))
        self.p.setFillColor(HexColor(CORAL));self.p.drawPath(path,fill=1,stroke=1)
        for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
            cx=x+px*dx;cy=y+py*dy
            self.polygon([(cx+1.4*dx,cy+1.4*dy),(cx-dx+1.15*dy,cy-dy-1.15*dx),
                          (cx-dx-1.15*dy,cy-dy+1.15*dx)],'#67404a')
def title(cols,rows,pitch):
    bits=[]
    if cols==6:bits.append('Extra column')
    if rows==5:bits.append('extra row' if bits else 'Extra row')
    if pitch!=17:
        bits.append(('dock-fit spacing' if pitch==13.5 else 'tighter spacing') if bits else 'Tighter spacing')
    return ' + '.join(bits) if bits else 'Current layout'


def positions_for(cols,rows,pitch):
    px=measured_pitch if cols==5 else aligned_pitch
    return [[(W/2+(col-(cols-1)/2)*px,mid_y+(row-(rows-1)/2)*pitch)
             for col in range(cols)] for row in range(rows)]

def game_stations(cols,rows):
    drow=(rows-1)//2
    # On five columns the center column serves both groups, one row apart.
    arow=drow+(1 if cols==5 else 0)
    acol=cols-2
    rocker={'up':(drow-1,1),'left':(drow,0),'right':(drow,2),'down':(drow+1,1)}
    action={'Y':(arow-1,acol),'X':(arow,acol-1),'B':(arow,acol+1),'A':(arow+1,acol)}
    used=set(rocker.values()) | set(action.values())
    assert len(used)==8 and (drow,1) not in used
    assert all(0<=r<rows and 0<=c<cols for r,c in used)
    return (drow,1),action

def legends(cols,rows):
    if cols==5:
        keys=[('7','8','9','÷','AC'),('4','5','6','×','CE'),
              ('1','2','3','−','%'),('0','.','±','+','=')]
        memory=('MC','MR','M−','M+','√')
    else:
        keys=[('7','8','9','÷','(',')'),('4','5','6','×','√','x²'),
              ('1','2','3','−','%','CE'),('0','.','±','+','=','AC')]
        memory=('MC','MR','M−','M+','π','1/x')
    if rows==5:keys.insert(0,memory)
    assert len(keys)==rows and all(len(row)==cols for row in keys)
    return keys

def switch(s,x,y,n):
    # Pads use the rotation of SW1 in the active board. The LED sits in its top gap.
    for dx in (-2.25,2.25):
        for dy in (-4.55,4.55):
            s.rect(x+dx-.7,y+dy-1.05,1.40,2.10,.25,'#b2bdb5','#707d73',.09)
    s.rect(x-3.0,y-3.0,6,6,.38,'#cbd1ca','#192a25',.18)
    for dx in (-2.24,2.24):
        for dy in (-2.24,2.24):s.dot(x+dx,y+dy,.24,'#617369')
    s.dot(x,y,1.76,'#273c35');s.dot(x,y,1.56,'#4f635a')
    s.rect(x-.55,y-4.17-.55,1.1,1.1,.09,'#ffd67b','#a88041',.09)
    s.text(x,y+5.14,f'{n:02}',4.0,'Head','#ecf1e8','center')

def draw_deck(s,mode,ox,oy,grid,px,py):
    rows,cols=len(grid),len(grid[0])
    deck_height=H-glass_bottom
    if mode=='bare':
        s.rect(ox,oy,W,deck_height,2,'#354840','#273a33',.20)
        for item in lands:
            s.rect(ox+W/2+item['x']-item['width']/2,
                   oy+deck_height-item['h']-item['height']/2,
                   item['width'],item['height'],item['r'],GOLD,'#ac8f55',.12)
    else:
        s.rect(ox-2.6,oy-2.0,W+5.2,deck_height+4,3.6,'#dfe6e2',METAL,.24)
        s.rect(ox,oy,W,deck_height,1.8,'#eff2ef','#b9c4bd',.16)
    def on_page(point):
        x,y=point
        return ox+x,oy+y-glass_bottom
    if mode=='game':
        pivot,action=game_stations(cols,rows)
        s.rocker(*on_page(grid[pivot[0]][pivot[1]]),px,py)
        for label,(r,c) in action.items():s.button(*on_page(grid[r][c]),label)
    else:
        keys=legends(cols,rows) if mode=='calculator' else None
        for r,row in enumerate(grid):
            for c,point in enumerate(row):
                x,y=on_page(point)
                if mode=='bare':switch(s,x,y,1+r*cols+c)
                else:s.button(x,y,keys[r][c] if keys else '')

def make(cols,rows,pitch):
    grid=positions_for(cols,rows,pitch)
    px=grid[0][1][0]-grid[0][0][0]
    if (cols,rows,pitch)==(5,4,17):
        for idx,(x,y) in enumerate([pt for row in grid for pt in row]):
            kx,ky=positions[f'SW{idx+1}']['xy']
            assert abs(x-(kx-61))<1e-5 and abs(y-(ky-192+H))<1e-5
    if cols==6:
        assert abs(grid[0][0][0]-CAP/2-active_left)<1e-6
        assert abs(grid[0][-1][0]+CAP/2+active_left-W)<1e-6
    gap=gap_to_dock(grid)
    path=OUT/f'LAB-{cols}x{rows}-{pitch:.1f}mm-r5.pdf'
    s=Sheet(path)
    s.text(15,15.3,'LAB Pocket Computer',11.5,'Head')
    s.text(200.9,15.3,'4-inch keypad study',9.8,'Body',MUTED,'right')
    s.line(15,19.1,200.9,19.1,LINE)
    s.text(15,31.8,f'{cols} columns × {rows} rows',24,'Head')
    s.text(15,40.1,f'{title(cols,rows,pitch)}   ·   {px:.2f} mm across   ·   {pitch:.1f} mm between rows',11.4,'Body',MUTED)
    for label,mode,ox,oy in [('Bare PCB','bare',17.6,58.7),('Standard case','standard',118.3,58.7),
                             ('Calculator case','calculator',17.6,166.8),('Game case','game',118.3,166.8)]:
        s.text(ox-2.4,oy-6.2,label,13.0,'Head')
        draw_deck(s,mode,ox,oy,grid,px,pitch)
    # Keep the page focused on the four views; flag only the physical dock result.
    s.line(15,254.0,200.9,254.0,LINE)
    if gap<0:
        s.text(15,260.6,'The bottom switch pads overlap the fixed dock contacts at this spacing.',9.6,'Head','#824935')
    else:
        s.text(15,260.6,f'The nearest switch pad clears the fixed dock contacts by {gap:.2f} mm in plan.',9.6,'Body',MUTED)
    s.text(15,268.7,'US Letter   ·   All four views print at actual size at 100%.',9.2,'Body',MUTED)
    s.line(175.5,269,200.9,269,INK,.23)
    for x in (175.5,200.9):s.line(x,267.8,x,270.2,INK,.23)
    s.text(188.2,267.1,'1 inch',7.7,'Body',MUTED,'center')
    s.p.showPage();s.p.save()
    return path

if __name__=='__main__':
    for rows in (4,5):
        for cols in (5,6):
            for pitch in ((17.,14.2) if rows==4 else (17.,14.2,13.5)):
                print(make(cols,rows,pitch).name)
