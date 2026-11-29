"""Harness envelopes and service checks. Model incoming gauge/insulation before build."""
from pathlib import Path
from math import sqrt
import json, sys, runpy, itertools
import numpy as np
import manifold3d as m
g=runpy.run_path(str(Path(__file__).with_name('geometry-r7.py')))
block,rr,load=g['block'],g['rr'],g['load']
def spline(points):
    # Round corners as quadratic Bezier arcs, preserving the exact endpoint coordinates.
    p=np.array(points,float); result=[p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        v=b-a; w=c-b
        reach=min(np.linalg.norm(v)/2,np.linalg.norm(w)/2,2.5)
        left=b-reach*v/np.linalg.norm(v);right=b+reach*w/np.linalg.norm(w)
        result.extend([(1-t)**2*left+2*t*(1-t)*b+t*t*right for t in np.linspace(0,1,5)])
    result.append(p[-1]);return np.array(result)
def tube(points,r):
    pts=spline(points); spheres=[m.Manifold.sphere(r,16).translate(p) for p in pts]
    return m.Manifold.batch_boolean([m.Manifold.batch_hull([a,b]) for a,b in zip(spheres,spheres[1:])],m.OpType.Add),round(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum(),2)
def parts(kind):
    width,length,th,y,bed,drop=g['cells'][kind]; surf=bed+.20+th
    # Sensor sits on the broad face close to the lead exit to avoid a hard loop over the pouch.
    yp=y-length/2
    sx={'jauch':0,'adafruit328':5.0,'batteryspace':-21}[kind]
    sy=yp+11 if kind!='batteryspace' else -21
    pieces={'NTC':block(sx,sy,4,14,surf,.50)}
    wires={}; lens={}; ends={'positive':(-27.1,-40.14,2.64),'return':(27.1,-38.63,2.64)}
    def lead(n,p,r):
        wires[n],lens[n]=tube(p,r)
    if kind=='jauch':
        for n,sign in [('positive',-1),('return',1)]:
            lead(n,[(sign*3,yp-.9,5.1),(sign*4.5,-39.3,5.0),(sign*13,-39.6,4.7),(sign*23,-38.8,4.3),(sign*26.5,-39.1,3.7),ends[n]],.78)
    elif kind=='adafruit328':
        pieces['JST-PH mated']=rr(-12,-32,16,6.0,1.21,5.5,.5)
        # Two lanes let the original 100 mm pair lie in the end bay. Both wires enter
        # the same side of the mated connector; the short adapter leaves the opposite side.
        for j,(n,sg) in enumerate([('positive',-1),('return',1)]):
            yy=sg*.52
            pts=[(24.5,yp-.65,5.8),(27.5,yp-1.7,5.8),(27.6,-35.6+yy,5.3),
                 (-19,-36.3+yy,5.4),(-24,-34+yy,5.3),(-23,-28.3+yy,5.3),
                 (-3,-28.5+yy,5.4),(0.8,-29.2+yy,5.5),(1.3,-32+yy,5.2),(-4.1,-32+yy,4.5)]
            # Stack the two wires in Z through the turnaround rather than crossing them in plan.
            pts=[(x,y,z+j*1.93+(1.8 if y>-30 and x<4 else 0)) for x,y,z in pts]
            lead(n+' factory',pts,.42)
            pts=[(-20.0,-32+yy,3.25+j*1.25),(-23,-32+yy,3.25+j*1.25),(-24.4,-36+yy,3.25+j*1.25),
                 ((-26.4 if j==0 else 19),(-38 if j==0 else -37.7),3.3+j*.7),ends[n]]
            lead(n,pts,.42)
    else:
        # The manufacturer lists a 32 mm connector lead but no exit datum or tolerances.
        # Place a 4.45 mm wide mated-wire envelope in the clear side bay.
        pieces['PicoBlade mated']=rr(-28.12,-17,4.45,13,1.31,4.0,.35)
        for n,sg in [('positive',-1),('return',1)]:
            xx=-28.12+sg*.46
            level=.9 if sg>0 else 0
            lead(n+' factory',[(-20+sg*.55,-44.55,4.5+level),(-23,-46.5,4.5+level),
                (xx,-46.4,4.5+level),(xx,-42,4.5+level),(xx,-23.5,3.75+level)],.39)
            pts=[(xx,-10.5,3.5+level),(xx,-8.1,3.7+level),(xx,-7.8,6.0+level),
                 (-29.75,-25,6.1+level),(-29.75,-38.7,4.25+level),(-29.70,-40.7,2.8+level)]
            if n=='positive': pts=pts[:3]+[(-28.65,-25,6.45),(-27.10,-35.5,6.45),(-26.60,-40.14,6.2),(-26.60,-40.14,3.5)]
            if n=='return':
                pts.extend([(-28.2,-40.9,2.54),(-26.1,-40.9,2.54),(25.8,-40.9,2.54),(27.3,-39.8,2.67)])
            pts.append(ends[n]);lead(n,pts,.36)
    # Separate insulated thermistor tails, with their own ground landing shared at W8.
    for nm,sg in [('NTC signal',-1),('NTC return',1)]:
        target=(-27.1,-38.63,2.19) if sg<0 else (27.1,-43.2,2.19)
        if kind!='batteryspace':
            pts=[(sx+sg*.55,sy-7,surf+.2),(sx+sg*.55,yp-1,surf+.19),
                 (sx+sg*1.2,yp-2,surf-.4),(sg*10,-40.8,7.25),(sg*23.5,-41.6,6.9),(target[0],target[1],4.3),target]
        else:
            pts=[(sx+sg*.4,sy-7+sg*.22,surf+.15),(-26.45,-29.6+sg*.55,surf+.25),
                 (-26.65,-30.3+sg*.4,surf+.20),(-26.5+sg*.32,-35.4,5.7),(-26.7+sg*.35,-39.1,3.4)]
            if sg>0:pts.extend([(-25,-39.9,2.60),(24.5,-39.9,2.60),(26.6,-39.6,2.63),(28.5,-39.7,4.5),(28.5,-42.5,4.45)])
            pts.append(target)
        lead(nm,pts,.12)
    if kind!='batteryspace':
        lead('rate strap',[(27.1,-40.14,2.27),(28.45,-40.65,2.53),(28.50,-42.85,2.55),(27.45,-43.2,2.29)],.15)
    for name,(xx,yy,zz) in ends.items():
        pieces[name+' solder joint']=g['cyl'](xx,yy,2.10,.70,.56,.33)
    return pieces,wires,lens
if __name__=='__main__':
    out=Path(sys.argv[1]);d=out/'mechanical';visual=out/'review'/'assembly-parts-r7';visual.mkdir(exist_ok=True)
    report={}
    for kind in g['cells']:
        p,w,l=parts(kind); fixed=load(d/f'{kind}-base-r7.stl');cell=g['cellbody'](kind)
        checks={};combo={**p,**w};slim=kind=='batteryspace'
        for name,b in combo.items():
            g['write'](b,visual/f'{kind}-{name.replace(" ","-")}-r7.stl')
            checks[name]={'cell':round(abs((cell^b).volume()),4),'base':round(abs((fixed^b).volume()),4)}
        for style in ('hills','dunes'):
            sh=load(d/f'{"slim" if slim else "standard"}-{style}-shell-r7.stl')
            for name,b in combo.items():
                checks[name][style]=round(max(abs((sh.translate((0,0,z))^b).volume()) for z in (0,.5,2,5,10)),4)
        crossing=max(abs((a^b).volume()) for a,b in itertools.combinations(w.values(),2))
        assert crossing<.005,(kind,crossing)
        assert all(max(c.values())<.005 for c in checks.values()),(kind,checks)
        print(kind,l,checks,flush=True);report[kind]={'path_length_mm':l,'max_wire_crossing_mm3':round(crossing,6),'intersections_mm3':checks}
    (out/'validation/harness-r7.json').write_text(json.dumps(report,indent=2)+'\n')
