from pathlib import Path
import sys
out=Path(sys.argv[1]);lib=out/'layout'/'LAB-study-r1.pretty';lib.mkdir(exist_ok=True)
# Local coordinates face the user looking down on the device rear. Mouth at y=0.
# All critical positions taken from Xunpu's drawing, sheet 1. Rounded dimensions
# on the noncritical shield outline are conservatively represented by a staircase.
def line(a,b,layer,width):
 return f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width {width}) (type default)) (layer "{layer}"))'
def contour(points,layer,width):
 return '\n'.join(line(a,b,layer,width) for a,b in zip(points,points[1:]+points[:1]))
body=[(-13.15,0),(13.30,0),(13.30,25),(-10.95,25),(-10.95,20),(-13.15,17.7)]
# This contour also includes the shell lands, signal tails and assembly clearance.
court=[(-14.60,.80),(-13.40,.80),(-13.40,-.25),(13.55,-.25),(13.55,.80),(14.65,.80),(14.65,4.40),(13.55,4.40),(13.55,21.95),(14.65,21.95),(14.65,25.35),(13.55,25.35),(13.55,26.95),(-10.98,26.95),(-10.98,25.35),(-12.75,25.35),(-12.75,21.95),(-11.20,21.95),(-11.20,20.10),(-13.40,17.80),(-13.40,4.40),(-14.60,4.40)]
def pad(n,x,y,w,h):
 return f'(pad "{n}" smd rect (at {x:.3f} {y:.3f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))'
s=['(footprint "Xunpu_SD-102-study-r1" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "Placement study. Independently verify pad geometry against the supplier before manufacture.")',
 '(fp_text reference "J4" (at 0 13) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
 '(fp_text value "SD-102" (at 0 15) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
 contour(body,'F.Fab',.1),contour(court,'F.CrtYd',.05),contour([(-12,-11),(12,-11),(12,21),(-12,21)],'Dwgs.User',.1)]
# 1 mm signal lands, narrow 0.7 for auxiliary switches as shown. 1.5 mm signal land
# length is inferred from the plotted outline. Do not release this study as a land pattern.
for i,x in enumerate([6.88,4.38,1.88,-.62,-3.12,-5.62,-8.12,-9.75,9.38,-11.05,-12.25],1):
 s.append(pad(i,-x,25.8,.7 if i in (10,11) else 1,1.5))
for x in [-13.65,13.65]: s.append(pad('SH',x,2.6,1.5,2.8))
for x in [-11.7,13.65]: s.append(pad('SH',x,24.05,1.5,2.8))
for x,d in [(11.5,1.1),(-9.5,1.6)]:
 s.append(f'(pad "" np_thru_hole circle (at {x} 23) (size {d} {d}) (drill {d}) (layers "*.Cu" "*.Mask"))')
(lib/'Xunpu_SD-102-study-r1.kicad_mod').write_text('\n'.join(s+[')']))
