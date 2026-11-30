"""Render the one-page actual-size review. Run after keymap_r1.py and cap_fit_r1.py."""
import json
import sys
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from keymap_r1 import ABC, NUM, SYMBOL, FN

repo,study=map(Path,sys.argv[1:3])
geometry=json.loads((repo/'hardware/rev-4/main-40-solid-posts-r4/studies/keypad-spacing-r3/review/LAB-40-keypad-layout-measurements-r3.json').read_text())
grid=geometry['minimum_switch_copper_clearance_through_all_positions']['centered6x5']
x0,xn=grid['first_last_switch_center_x']
pitch=(xn-x0)/5
ys=[v-geometry['glass_lower_edge_from_top'] for v in grid['row_centers_from_pcb_top']]
h=geometry['board_height']-geometry['glass_lower_edge_from_top']
assert abs(pitch-12.386)<1e-6 and abs(ys[1]-ys[0]-13.5)<1e-6
assert abs(x0-5-geometry['active_screen_edges_from_left'][0])<1e-6
data=json.loads((study/'validation/typing-r1.json').read_text())
fit=json.loads((study/'validation/cap-clearance-r1.json').read_text())['pairs']
assert fit['side_both_down_inward_1.3deg']['overlap_mm3']>0
trial=fit['trial_11.60_flange_side_both_down_inward_1.3deg']['gap_mm']
assert trial>0
for tag,path in [('normal','lato/Lato-Regular'),('heavy','lato/Lato-Heavy'),('mono','dejavu/DejaVuSansMono'),('monoBold','dejavu/DejaVuSansMono-Bold')]:
    pdfmetrics.registerFont(TTFont(tag,'/usr/share/fonts/truetype/'+path+'.ttf'))
p=canvas.Canvas(str(study/'review/LAB-40-6x5-thumb-keyboard-r1.pdf'),pagesize=letter,invariant=1)
p.setTitle('LAB Pocket • 6 × 5 thumb keyboard');p.setAuthor('LAB Pocket Computer')
INK='#233733'; MUTED='#41584f'; LINE='#b9c7c1'; CORAL='#ed8991'; PAPER='#f4f5ef'
def txt(x,y,s,size=10,font='normal',col=INK,align='left'):
    p.setFont(font,size);p.setFillColor(HexColor(col))
    {'left':p.drawString,'right':p.drawRightString,'center':p.drawCentredString}[align](x*mm,letter[1]-y*mm,s)
def line(x,y,x1,y1,col=LINE,lw=.23):
    p.setStrokeColor(HexColor(col));p.setLineWidth(lw*mm);p.line(x*mm,letter[1]-y*mm,x1*mm,letter[1]-y1*mm)
def rect(x,y,w,h,r,fill,stroke):
    p.setFillColor(HexColor(fill));p.setStrokeColor(HexColor(stroke));p.setLineWidth(.22*mm)
    p.roundRect(x*mm,letter[1]-(y+h)*mm,w*mm,h*mm,r*mm,fill=1,stroke=1)
def circle(x,y,r,col):
    p.setFillColor(HexColor(col));p.circle(x*mm,letter[1]-y*mm,r*mm,fill=1,stroke=0)
def deck(ox,oy,reference):
    rect(ox-2.6,oy-2,85.2,h+4,3.6,'#dfe6e2','#7c8e86')
    rect(ox,oy,80,h,1.8,'#eff2ef','#b9c4bd')
    for i in range(30):
        r,c=divmod(i,6);x,y=ox+x0+c*pitch,oy+ys[r]
        utility=i>=FN
        if utility:
            big=('Fn','Space','Back','Enter')[i-FN];small=''
        elif reference:
            big=NUM[i];small=SYMBOL[i] if SYMBOL[i]!=big else ''
        else:
            big=ABC[i].upper();small=NUM[i]
        circle(x,y,5,'#637a6f' if utility or reference else '#985762')
        circle(x,y,4.87,'#d8e3dc' if utility or reference else '#f5bec2')
        circle(x,y,4.65,('#cedbd2' if utility else '#e7ebe6') if reference or utility else CORAL)
        color='#213c32' if reference or utility else '#4b2835'
        if utility:
            txt(x,y+1.02,big,8.1 if len(big)>3 else 9,'heavy',color,'center')
        else:
            # A second, smaller legend stays inside the flat 9.4 mm crown.
            if small:txt(x,y-1.63,small,6.6,'monoBold',color,'center')
            txt(x,y+(2.50 if small else 1.24),big,10.8,'monoBold',color,'center')

txt(12,14,'LAB Pocket Computer',12,'heavy')
txt(204,14,'Keyboard case  /  R1',10,'normal',MUTED,'right')
line(12,18.4,204,18.4)
txt(12,31,'6 × 5 thumb keyboard',24,'heavy')
txt(12,38.1,'Alphabetical keys   ·   10 mm caps   ·   12.39 mm across × 13.50 mm down',10.8,'normal',MUTED)
txt(15.1,49.4,'Printed keycaps',13,'heavy');txt(116.6,49.4,'Number and symbol map',13,'heavy')
txt(15.1,55,'Small legends show the number layer.',9.3,'normal',MUTED)
txt(116.6,55,'Small legends show what holding Fn types.',9.3,'normal',MUTED)
deck(17.5,60,False);deck(119,60,True)
txt(12,152,'Tap Fn',10.5,'heavy');txt(32,152,'Switch letters and numbers. Back erases one character. Enter starts a new line.',10)
txt(12,158,'Hold Fn',10.5,'heavy');txt(32,158,'Type capitals in letter mode or the upper symbols in number mode. Release to resume.',10)
line(12,163,204,163)
txt(12,172,'Typing test',15,'heavy')
txt(12,178,'Simulated key-downs include Fn. Each example starts and finishes in letter mode.',9.6,'normal',MUTED)
for x,t in [(12,'Typed text'),(122,'Characters'),(159,'Key-downs'),(200,'Mode switches')]:
    txt(x,185,t,9.2,'heavy',INK,'left' if x==12 else 'right')
line(12,187.3,204,187.3)
for i,(example,result) in enumerate(data['examples'].items()):
    y=193+5.65*i
    txt(12,y,example,9.2,'mono')
    for x,key in ((122,'characters'),(159,'key_downs'),(200,'mode_taps')):
        txt(x,y,str(result[key]),9.4,'normal',INK,'right')
line(12,219.8,204,219.8)
txt(12,227,'Keymap coverage',11,'heavy')
txt(12,233,'All 95 printable ASCII characters and all 9,025 ordered character pairs round-tripped in software.',9.6)
txt(12,240.7,'Adjacent-key fit',11,'heavy')
txt(12,246.7,'Neighboring 12.16 mm flanges touch in the modeled two-key press. Both caps move 0.10 mm inward',9.5)
txt(12,252.0,f'and tilt 1.3° at full stroke. A trial 11.60 mm flange leaves {trial:.2f} mm. Retention and thumb feel need a print.',9.5)
line(12,258.5,204,258.5)
txt(12,266.5,'US Letter   ·   Print at 100% for actual size',9.5,'normal',MUTED)
line(178.6,267,204,267,INK)
for x in (178.6,204):line(x,265.9,x,268.1,INK)
txt(191.3,264.8,'1 inch',7.7,'normal',MUTED,'center')
p.showPage();p.save()
