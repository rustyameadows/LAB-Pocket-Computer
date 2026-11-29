"""Provide 0.22 mm copper-to-NPTH clearance at the three front locating posts."""
from pathlib import Path
import math,re
root=Path(__file__).resolve().parents[1]
board_path=next((root/'40').glob('*.kicad_pcb'))
if 'LAB-Locked:Wurth-9774020633R-NPTH-clearance' in board_path.read_text():
    raise SystemExit('The front lands have already been updated.')
lib=root/'LAB-Locked.pretty';lib.mkdir(exist_ok=True)
original='Mounting_Wuerth_WA-SMSI-M1.6_H2mm_9774020633';name='Wurth-9774020633R-NPTH-clearance'
def land(s):
    # ID 2.54/OD 4.24. Keep 2.10 mm NPTH; original annular area is preserved within 1%.
    s=s.replace('1.525','1.695').replace('(size 0.95 0.95)','(size 0.85 0.85)').replace('(width 0.95)','(width 0.85)')
    # Replace the four original paste-sector strokes with four contained annular apertures.
    pat=r'(?ms)^(\s*?)\(pad "" smd custom\n.*?^\1\)'
    def paste(m):
        t=m[0]
        if '"F.Paste"' not in t:return t
        x,y=map(float,re.search(r'\(at ([-.\d]+) ([-.\d]+)',t).groups())
        theta=math.atan2(y,x);ring=1.695
        ox,oy=ring*math.cos(theta),ring*math.sin(theta)
        pts=[]
        for rad,angles in [(1.99,range(-37,38)),(1.33,range(37,-38,-1))]:
            for deg in angles:
                a=theta+math.radians(deg);pts.append(f'(xy {rad*math.cos(a)-ox:.6f} {rad*math.sin(a)-oy:.6f})')
        uid=re.search(r'\(uuid "[^"]+"\)',t)
        return m[1]+f'(pad "" smd custom (at {ox:.6f} {oy:.6f}) (size 0.20 0.20) (layers "F.Paste") (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts {" ".join(pts)}) (width 0) (fill yes))) '+(uid[0] if uid else '')+')'
    return re.sub(pat,paste,s)
template=Path('/usr/share/kicad/footprints/Mounting_Wuerth.pretty',original+'.kicad_mod').read_text()
(lib/(name+'.kicad_mod')).write_text(land(template).replace(f'(footprint "{original}"',f'(footprint "{name}"'))
p=next((root/'40').glob('*.kicad_pcb'));s=p.read_text()
pattern=r'(?ms)^\t\(footprint "Mounting_Wuerth:'+re.escape(original)+r'".*?^\t\)'
s,n=re.subn(pattern,lambda m:land(m[0]).replace('Mounting_Wuerth:'+original,'LAB-Locked:'+name),s);assert n==3
p.write_text(s)
tbl=root/'40/fp-lib-table';s=tbl.read_text().strip()
if '"LAB-Locked"' not in s:tbl.write_text(s[:-1]+' (lib (name "LAB-Locked")(type "KiCad")(uri "${KIPRJMOD}/../LAB-Locked.pretty")(options "")(descr "")))\n')
