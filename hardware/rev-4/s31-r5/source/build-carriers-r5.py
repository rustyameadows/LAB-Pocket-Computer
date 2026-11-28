"""Construct two integrated squiggle LCD carriers. Units mm. XY origin is pixel centre, +Y up."""
import argparse
import json
import math
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh
from shapely import Polygon, LineString, box
from shapely.geometry.polygon import orient

def block(x0,y0,z0,x1,y1,z1):
    return m.Manifold.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))

def extrude(poly,z0,z1):
    poly=orient(poly,1)
    loops=[np.asarray(r.coords)[:-1] for r in (poly.exterior,*poly.interiors)]
    return m.CrossSection(loops,m.FillRule.NonZero).extrude(z1-z0).translate((0,0,z0))

def across(points, edge, side, y, width):
    # Local coordinates are outward from the wall and height from PCB rear.
    return extrude(Polygon(points),-width/2,width/2).transform([[side,0,0,edge],[0,0,1,y],[0,1,0,0]])

def wave(active):
    # Same two oscillations per edge and rounded tangent corners as the R3 squiggle.
    c=active/2-.85
    q=[(active/2+.66+1.34*(.5+.5*math.cos(4*math.pi*t)), -c+2*c*t)
       for t in np.linspace(0,1,145,endpoint=False)]
    q.extend((c+2.85*math.cos(a),c+2.85*math.sin(a)) for a in np.linspace(0,math.pi/2,26,endpoint=False))
    points=[]
    for _ in range(4):
        points.extend(q);q=[(-y,x) for x,y in q]
    return Polygon(points)

def crown(outline,window,under):
    rays=[LineString([(0,0),(85*math.cos(a),85*math.sin(a))]) for a in np.arange(720)*2*math.pi/720]
    section=[(.18,0),(.05,.07),(0,.20),(0,.84),(.045,1.01),(.14,1.14),(.28,1.20)]
    rings=[]
    for inset,z in section:
        hits=outline.buffer(-inset).exterior.intersection(rays)
        rings.extend([h.x,h.y,under+z] for h in hits)
    n=len(rays);tris=[]
    for j in range(len(section)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;tris.extend([(a,b,b+n),(a,b+n,a+n)])
    bot=len(rings);rings.extend([(0,0,under),(0,0,under+1.2)]);top=bot-n
    for i in range(n):
        j=(i+1)%n;tris.extend([(bot,j,i),(bot+1,top+i,top+j)])
    blank=m.Manifold(m.Mesh(np.asarray(rings,np.float32),np.asarray(tris,np.uint32)))
    u=window/2
    return blank-block(-u,-u,under-1,u,u,under+2)

def mesh(body,path):
    assert body.status()==m.Error.NoError and len(body.decompose())==1
    raw=body.to_mesh()
    obj=trimesh.Trimesh(raw.vert_properties[:,:3],raw.tri_verts,process=True)
    assert obj.is_volume and obj.is_watertight and obj.is_winding_consistent
    obj.export(path)

def build(root,s,p,datum):
    W,H,A=p['board_width'],p['board_height'],p['active']
    cx=101;cy=192-H+W/2
    left=-A/2-p['active_left'];right=left+p['width'];top=A/2+p['active_top'];bottom=top-p['height']
    glass=box(left,bottom,right,top);base=4.75;surface=base+p['thickness'];under=surface+.36
    clip_y=[cy-y for y in datum['clip_board_y']]
    # Enclose all glass corners and every hook root. Keep the original profile on the 5825.
    reference=wave(A);band=7.58 if s=='34' else 4.95
    required=glass.buffer(.38)
    for sign in (-1,1):
        for y in clip_y:
            x=sign*(W/2+.76)
            required=required.union(box(x-.51,y-1.78,x+.51,y+1.78))
    while not reference.buffer(band,quad_segs=32).buffer(-.22).covers(required):band+=.05
    outline=reference.buffer(band,quad_segs=32)
    window=A+.7
    parts=[crown(outline,window,under)]
    clip_width=3.45
    for sign in (-1,1):
        for y in clip_y:
            edge=sign*W/2
            # The long spring arm flexes outward. A ramp leads onto a short horizontal seat.
            pts=[(.21,under+.25),(1.22,under+.25),(1.22,-.83),(.30,-.99),
                 (-.55,-.38),(-.55,-.16),(.21,-.16)]
            parts.append(across(pts,edge,sign,y,clip_width))
            # Three-dimensional seat sets PCB Z separately from the flexible jaw.
            parts.append(across([(-.97,1.60),(.27,1.60),(.27,under+.22),(-.97,2.36)],edge,sign,y-math.copysign(3.2,y),.98))
    # Sliding tracks capture the backlight chassis. All LCD loads fall at its inactive margins.
    tabs=[]
    for side,edge in ((-1,left),(1,right)):
        for y in (bottom+10.5,top-11.0):
            section=[(.22,under+.24),(1.36,under+.24),(1.36,base-.96),
                     (.25,base-.96),(-.90,base-.31),(-.90,base-.19),(.22,base-.19)]
            parts.append(across(section,edge,side,y,7.4))
        # A backing land beside each upper rail accepts a removable strip of existing 3M 5413.
        y=top-10.9
        parts.append(across([(.24,under+.19),(1.65,under+.19),(1.65,base-.06),(.24,base-.06)],
                            edge,side,y+6.7,5.25))
        tabs.append([edge,side,y+6.7])
    for x in (left+.20*p['width'],right-.20*p['width']):
        parts.append(block(x-2.35,bottom-1.07,base-.05,x+2.35,bottom-.10,under+.22))
    # A tapered key beneath the left slide rail fixes the longitudinal position without a visible fastener.
    hx,hy=datum['hole_board_xy'];hx-=cx;hy=cy-hy
    rail_x=left-.37
    parts.append(block(rail_x-1.1,hy-1.50,1.60,hx+1.70,hy+1.50,base-.24))
    parts.append(block(rail_x-1.1,hy-1.50,base-.40,rail_x+.06,hy+1.50,under+.22))
    peg=m.Manifold.cylinder(.32,.62,.85,48).translate((hx,hy,.30))
    parts.extend([peg,m.Manifold.cylinder(1.09,.85,.85,48).translate((hx,hy,.60))])
    body=m.Manifold.batch_boolean(parts,m.OpType.Add).simplify(.002)
    assert len(body.decompose())==1
    pane=block(left,bottom,base,right,top,surface)
    assert abs((body^pane).volume())<1e-6
    # Entire insertion sweep from open top to lower stops; allow the installed LCD to actually reach the stops.
    swept=block(left,bottom-.10,base,right,top+p['height']+10,surface)
    assert abs((body^swept).volume())<1e-5
    # The folded LCD ribbon passes between the lower stops through the same insertion stroke.
    fx=left+p['tongue_center_x']
    ribbon_sweep=block(fx-10.45,bottom-1.73,1.75,fx+10.45,top+p['height']+12,base+.45)
    assert abs((body^ribbon_sweep).volume())<1e-5
    pcb=block(-W/2,-H+W/2,0,W/2,W/2,1.6) - m.Manifold.cylinder(1.8,1.15,1.15,80).translate((hx,hy,-.1))
    assert abs((body^pcb).volume())<1e-5
    fit=body.rotate((180,0,0)).translate((0,0,under+1.2))
    mesh(fit,root/'print'/f'LAB-S31-{s}-integrated-squiggle-r5.stl')
    # Keep the original pose for Blender assembly import and geometric clearance checks.
    mesh(body,root/'source'/f'LAB-S31-{s}-carrier-mounted-r5.stl')
    # Board-view envelope and contact pads use the same millimetre datums.
    drafting={'outline':[[cx+x,cy-y] for x,y in outline.simplify(.024).exterior.coords],
              'seats':[[cx+sign*(W/2-.42),cy-y+math.copysign(3.2,y)] for sign in (-1,1) for y in clip_y]}
    (root/'source'/f'carrier-plan-{s}-r5.json').write_text(json.dumps(drafting,separators=(',',':')))
    stats={'window':window,'outer':round(outline.bounds[2]*2,3),'pcb_width':W,
           'wave_band_min':round(outline.exterior.distance(box(-window/2,-window/2,window/2,window/2).boundary),3),
           'peak_band':round((outline.bounds[2]*2-window)/2,3),'top_z':round(under+1.2,3),
           'glass_top':surface,'active_margin':p['active_margin'],'xy_center_kicad':[cx,cy],
           'opening_clearance_per_edge':.35,'pcb_hook_bite':.55,'bottom_glass_stops_clearance':.10,
           'glass_chassis_play_lateral':.22,'max_side_overhang':round(outline.bounds[2]-W/2,3),
           'tape_lands':tabs,'triangle_count':body.num_tri(),'volume_mm3':round(body.volume(),2)}
    print(s,stats,flush=True)
    return stats

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);args=parser.parse_args()
    root=args.root;panels=json.loads((root/'source/panel-envelopes-r5.json').read_text())
    datums=json.loads((root/'source/mount-datums-r5.json').read_text())
    data={s:build(root,s,p,datums[s]) for s,p in panels.items()}
    (root/'validation/nominal-fit-r5.json').write_text(json.dumps(data,indent=2)+'\n')
