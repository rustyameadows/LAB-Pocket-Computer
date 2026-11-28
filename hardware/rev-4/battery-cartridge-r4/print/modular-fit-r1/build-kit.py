"""Build the separable 4-inch R5 fit kit. Arguments: repository, working folder, output."""
import json,re,runpy,sys
from pathlib import Path
import numpy as np
import trimesh as tm
import manifold3d as m

repo,w,out=map(Path,sys.argv[1:])
hw=repo/'hardware'
src=hw/'rev-4/battery-cartridge-r4/source'
pcb=next((src.parent/'electrical/40').glob('*.kicad_pcb')).read_text()
base=runpy.run_path(str(hw/'rev-a/print/make_model.py'))
old=runpy.run_path(str(hw/'rev-2/print/make-print-v9b.py'))
pad,cyl,union=map(base.get,('pad','cylinder','union'))
width,length=80,163.765
holes=[(38.,124.),(65.5,15.)]
# Use KiCad’s routed outer edge and both internal cut-outs.
rings=json.loads((w/'outline.json').read_text())
board=m.CrossSection(rings,m.FillRule.EvenOdd).extrude(12).translate((0,0,-.01))
def relief(side):
    h=np.load(w/(side+'.npy')).round(3)
    for x,y in holes:
        row=round(y/length*1638);col=int(x*10)
        assert h[row-12:row+13,col-12:col+13].min()>2.48
    return old['height_solid'](h).scale((1,length/163.8,1)) ^ board

f,r=map(relief,['front','rear'])
digits=('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')
segments=dict(a=(0,.78,1.02,.40),b=(.34,.4,.4,.83),c=(.34,-.4,.4,.83),
              d=(0,-.78,1.02,.40),e=(-.34,-.4,.4,.83),f=(-.34,.4,.4,.83),g=(0,0,1.02,.4))
labels=re.findall(r'\(gr_text "(\d{2})"\s+\(at ([\d.]+) ([\d.]+) 0\)\s+\(layer "F.SilkS"\)',pcb)
assert sorted(n for n,_,_ in labels)==[f'{v:02}' for v in range(1,21)]
raised=[]
for label,x,y in labels:
    for d,offset in zip(label,(-.68,.68)):
        for seg in digits[int(d)]:
            dx,dy,sx,sy=segments[seg]
            raised.append(pad(float(x)-61+offset+dx,192-float(y)+dy,sx,sy,.07,.78,1.18))
# Include the four low board-side strike envelopes on the exposed PCB.
for p in json.loads((src/'swap-frames-r1/checks/nominal-fit-r1.json').read_text())['locations']:
    x,y=p['strike_kicad']
    raised.append(pad(x-61,192-y,2,6,.08,.78,1.47))
f=f+union(raised)
# Shallow port openings and the two unthreaded battery mount pilot holes.
cuts=[pad(40,.58,7.30,2.40,.28,1.59,3.39),
      cyl(0,0,0,3.05,1.55).rotate((0,90,0)).translate((.05,192-62.5,3.26))]
cuts.extend(pad(x,1.75,10.65,2.35,.22,1.10,1.85) for x in (18,62))
cuts.extend(cyl(40,192-y,1.80,1.55,.68) for y in (78.8,168.4))
r=r-union(cuts)
sockets=union([cyl(x,y,-.02,1.87,1.12) for x,y in holes])
f=(f-sockets).set_tolerance(.005)
r=(r-sockets).mirror((1,0,0)).translate((width,0,0)).set_tolerance(.005)
pin=union([cyl(0,0,0,.16,.76,.9),cyl(0,0,.16,2.88,.9),cyl(0,0,3.04,.16,.9,.76)])
# Front view (+Y up): the inactive strip below the pixels is wider than above.
# Use the metal and glass dimensions from the panel assembly, with a shallow active border.
screen=pad(0,0,74.63,78.78,.58,0,.818)+pad(0,0,74.83,78.98,.6,.730,1.460)
window=base['rounded'](0,2.075,71.93,71.93,.28)
groove=(window-window.offset(-.45)).extrude(.24).translate((0,0,1.24))
screen=screen-groove

def read_stl(path):
    t=tm.load_mesh(path,process=True)
    return m.Manifold(m.Mesh(np.float32(t.vertices),np.uint32(t.faces)))
def bed(part):
    x0,y0,z0,x1,y1,z1=part.bounding_box()
    return part.translate((-(x1+x0)/2,-(y1+y0)/2,-z0))
# Native carrier uses KiCad +Y down. Turn the broad LCD-bonding face onto the bed.
carrier=bed(read_stl(src/'hidden-mount-study-r1/cradle-study-r1.stl').rotate((180,0,0)))
frame=bed(read_stl(src/'sculpted-wave-r5/cad/LAB-40-sculpted-wave-mounted-r5.stl'))
pieces={'pcb-front':f,'pcb-rear-camera':r,'screen-5795':screen,
        'screen-carrier':carrier,'registration-pin':pin,'coral-frame-r5':frame}
for key,solid in pieces.items():
    assert solid.status()==m.Error.NoError and len(solid.decompose())==1,(key,solid.status())
    verts,faces=old['printable_arrays'](solid)
    mesh=tm.Trimesh(verts,faces,process=False)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,key
    mesh.export(out/f'LAB-40-{key}-kit-r1.stl')
    print(key, mesh.extents.round(3),len(faces),flush=True)
# Brims are two millimetres. Split board lies seam-down, carrier lies rail-down.
items=[('PCB front',f,4.5,46),('PCB rear with camera',r,90.5,46),
       ('4 inch screen',screen,213.9,82),('Hidden screen carrier',carrier,213.9,173),
       ('Alignment pin A',pin,119,34),('Alignment pin B',pin,131,34)]
base['plate_3mf'].__globals__['arrays']=old['printable_arrays']
base['plate_3mf'](items,w/'layout.3mf')
