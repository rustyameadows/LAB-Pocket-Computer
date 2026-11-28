"""Build a self-contained LCD carrier and a separately removable decorative trim.
Usage: python build-split-r6.py path/to/s31-r5 path/to/s31-r6
The stored R5 PCB and LCD installation are the mechanical reference.
"""
import argparse
import json
import math
import runpy
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh
from shapely import box
from shapely.ops import unary_union

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("host", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()
host, out = args.host, args.out
source = runpy.run_path(str(host / "source/build-carriers-r5.py"))
block, across, extrude = (source[name] for name in ("block", "across", "extrude"))
union = lambda items: m.Manifold.batch_boolean(items, m.OpType.Add)
panels = json.loads((host / "source/panel-envelopes-r5.json").read_text())
datums = json.loads((host / "source/mount-datums-r5.json").read_text())
nominal = json.loads((host / "validation/nominal-fit-r5.json").read_text())

def read_solid(path):
    raw = trimesh.load_mesh(path, process=True)
    return m.Manifold(m.Mesh(np.asarray(raw.vertices, np.float32), np.asarray(raw.faces, np.uint32)))

def rounded_rect(x0, y0, x1, y1, radius):
    return box(x0+radius,y0+radius,x1-radius,y1-radius).buffer(radius,quad_segs=12)

def no_overlap(a,b,context):
    overlap=(a^b).volume()
    assert abs(overlap)<.0001,(context,overlap)

def save_pair(code,role,body):
    assert body.status()==m.Error.NoError and len(body.decompose())==1
    top=body.bounding_box()[5]
    for sub,pose,obj in (("source","installed",body),("print","print",body.rotate((180,0,0)).translate((0,0,top)))):
        path=out/sub/f"LAB-S31-{code}-{role}-{pose}-r6.stl"
        source["mesh"](obj.simplify(.0005),path)
        reloaded=trimesh.load_mesh(path)
        assert reloaded.is_watertight and reloaded.is_volume and len(read_solid(path).decompose())==1
        if pose=="print":assert abs(reloaded.bounds[0,2])<.001

def build(code,p):
    width,height,active=p["board_width"],p["board_height"],p["active"]
    cy=192-height+width/2
    left=-active/2-p["active_left"];right=left+p["width"]
    top=active/2+p["active_top"];bottom=top-p["height"]
    base=4.75;surface=base+p["thickness"]
    cut=surface+.26;rim_bottom=surface+.22;rim_top=surface+1.10
    trim_bottom=rim_top+.24
    board_clips=[cy-y for y in datums[code]["clip_board_y"]]
    stations=(22.3,-22.3) if code=="34" else (18.5,-18.5)
    old=read_solid(host/"source"/f"LAB-S31-{code}-carrier-mounted-r5.stl")
    # Only the independently verified PCB catches, indexing post, rail backs, tape lands
    # and lower LCD stops survive this cut. Reconnect them with a slim structural rim.
    lower=old ^ block(-60,-60,-3,60,60,cut)
    glass=rounded_rect(left,bottom,right,top,.38)
    footprint=[glass.buffer(1.65,quad_segs=16)]
    for side,edge in ((-1,left),(1,right)):
        for y in board_clips:
            seat=y-math.copysign(3.2,y)
            inner=edge-side*.48;outer=side*(width/2+1.38)
            footprint.append(rounded_rect(min(inner,outer),min(y-1.86,seat-.65),
                                          max(inner,outer),max(y+1.86,seat+.65),.45))
        for y in stations:
            inside=edge-side*.48;outside=side*(width/2+.44)
            footprint.append(rounded_rect(min(inside,outside),y-2.85,max(inside,outside),y+2.85,.40))
    rim=extrude(unary_union(footprint).difference(glass.buffer(-.82)),rim_bottom,rim_top)
    fixed=[lower,rim];arms=[];seats=[]
    for sign in (-1,1):
        edge=sign*width/2
        for y in stations:
            # The receiver is part of the carrier. The trim springs only touch these
            # external receivers. PCB jaws are at separate Y positions.
            fixed.append(across([(-.25,2.68),(.30,2.68),(.30,3.03),(.92,3.41),
                                 (.92,3.61),(.30,4.16),(.30,rim_top),(-.25,rim_top)],edge,sign,y,3.52))
            for sense in (-1,1):
                fixed.append(across([(-.24,3.30),(1.38,3.30),(1.38,4.28),(.30,4.92),
                                     (.30,rim_top),(-.24,rim_top)],edge,sign,y+sense*2.36,.80))
            # Ramped teeth cam out on removal. Toe and guide cheeks are above the PCB.
            section=[(1.08,trim_bottom+.24),(1.87,trim_bottom+.24),(1.87,2.72),
                     (1.26,2.42),(.64,2.87),(.64,3.05),(1.08,3.32)]
            arms.append((sign,across(section,edge,sign,y,3.50)))
            seats.append(across([(-.19,rim_top),(.25,rim_top),(1.38,trim_bottom+.18),
                                 (-.19,trim_bottom+.18)],edge,sign,y,2.5))
    carrier=union(fixed)
    reference=source["wave"](active)
    original_band=(nominal[code]["outer"]-active)/2-2
    outline=reference.buffer(original_band,quad_segs=32)
    face=source["crown"](outline,active+.70,trim_bottom)
    trim=union([face,*seats,*[obj for _,obj in arms]])
    for body in (trim,carrier):
        assert body.status()==m.Error.NoError and len(body.decompose())==1
    pane=block(left,bottom,base,right,top,surface)
    ribbon_x=left+p["tongue_center_x"]
    flex=block(ribbon_x-10.45,bottom-1.73,1.75,ribbon_x+10.45,top+p["height"]+12,base+.45)
    motion=block(left,bottom-.10,base,right,top+p["height"]+10,surface)
    hole_x,hole_y=datums[code]["hole_board_xy"]
    pcb=block(-width/2,-height+width/2,0,width/2,width/2,1.6)-m.Manifold.cylinder(2,1.15,1.15,80).translate((hole_x-101,cy-hole_y,-.1))
    for body,description in [(carrier,"carrier"),(trim,"trim")]:
        for target,what in ((pane,"panel"),(pcb,"board"),(flex,"flex")):no_overlap(body,target,description+'/'+what)
    no_overlap(carrier,motion,'LCD slide path')
    no_overlap(carrier,trim,'nominal assembly')
    # Retention is demonstrably present on the bare carrier: front/back, both sides
    # and lower end. The existing two rear tape tabs close the upper slide-in end.
    for direction in ((0,0,.45),(0,0,-.40),(.42,0,0),(-.42,0,0),(0,-.35,0)):
        assert (carrier ^ pane.translate(direction)).volume()>.005,('unrestrained LCD',direction)
    # Validate the snap envelope during both phases of straight removal. Model spring
    # travel with a clamped cantilever displacement distribution; this is a geometry
    # check. Real print force, layer adhesion and wear require a fit trial.
    lift_positions=np.arange(0,7,.10)
    def released_arm(obj,sgn,travel):
        def bend(pt):
            x,y,z=pt
            r=min(1,max(0,(trim_bottom-z)/(trim_bottom-3.05)))
            return (x+sgn*travel*r*r*(1.5-.5*r),y,z)
        return obj.warp(bend)
    for sign,arm in arms:
        for travel in np.linspace(0,.52,8):no_overlap(carrier,released_arm(arm,sign,travel),'latch release')
        released=released_arm(arm,sign,.52)
        for lift in lift_positions:no_overlap(carrier,released.translate((0,0,lift)),'trim lift')
    for lift in (.3,.6,1.0):
        if (trim.translate((0,0,lift))^carrier).volume()>.001:break
    else:raise AssertionError('no positive latch engagement')
    save_pair(code,'lcd-carrier',carrier);save_pair(code,'squiggle-accessory',trim)
    return dict(panel=p["product"],host="S31 R5",lcd_above_pcb_mm=3.15,
                active_inset_mm=p["active_margin"],clearance_above_lcd_to_trim_face_mm=round(trim_bottom-surface,3),
                trim_outer_width_mm=round(trim.bounding_box()[3]-trim.bounding_box()[0],3),
                lowest_accessory_z_above_pcb_front_mm=round(trim.bounding_box()[2]-1.6,3),
                accessory_catches=4,receiver_tooth_overlap_mm=.28,simulated_outward_release_mm=.52,
                independent_carrier_front_lip_mm=.82,carrier_top_z_mm=rim_top,trim_face_z_mm=trim_bottom+1.2,
                pcb_latch_centres_y=board_clips,accessory_latch_centres_y=list(stations),
                carrier_volume_mm3=round(carrier.volume(),1),trim_volume_mm3=round(trim.volume(),1))
for folder in ('source','validation','print'): (out/folder).mkdir(exist_ok=True,parents=True)
result={s:build(s,p) for s,p in panels.items()}
(out/'validation/fit-r6.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
