"""R2 changes only the window of the flat frame and the lower shell of the wave.
Millimetres, front view about the active pixel centre. Positive Z is out of the PCB."""
from pathlib import Path
import json, runpy
import manifold3d as m
import numpy as np
import trimesh
from shapely import LineString, Polygon, box
from shapely.affinity import translate

ROOT=Path(__file__).resolve().parent
PREVIOUS=ROOT.with_name('swap-frames-r1')
old=runpy.run_path(str(PREVIOUS/'build-frames-r1.py'))
block,prism,combine,export=[old[n] for n in ('block','prism','combine','export')]
GLASS,STATIONS=old['GLASS'],old['Y_STATIONS']
BOARD_FACE=1.60
WINDOW_RADIUS=.75
WINDOW_HALF=36.425

def rounded_window():
    h=WINDOW_HALF-WINDOW_RADIUS
    return box(-h,-h,h,h).buffer(WINDOW_RADIUS,quad_segs=32)

def flat_frame():
    face=old['low_squiggle']()
    low,high=face.bounding_box()[2::3]
    # Replace just the inner edge of the R1 face; the wave outline is the same solid.
    ring_blank=face+block(-36.9,-36.9,low,36.9,36.9,high)
    return old['apply_mount'](ring_blank-prism(rounded_window(),low-1,high+1))

def radial_profile(poly, rays):
    return np.array([np.hypot(p.x,p.y) for p in poly.exterior.intersection(rays)])

def sculpted_shell():
    parent_xy=json.loads((PREVIOUS/'references/frosted-wave-parent-outline-r1.json').read_text())
    parent=Polygon([(x-37.0,37.06-y) for x,y in parent_xy])
    window=box(-36.465,-36.465,36.465,36.465)
    cavity=GLASS.buffer(.60,quad_segs=24)
    crown_base=box(-36.0,-40.15,36.0,36.0).buffer(4,quad_segs=20)
    # The landing follows the board sides. The keypad-facing toe covers the flex.
    toe=box(-38,-43.6,38,38).buffer(2,quad_segs=32)
    angles=np.arange(720)*np.pi/360
    for profile in [window,GLASS,toe]:
        xy=np.array(profile.exterior.coords)[:-1]
        angles=np.r_[angles,np.arctan2(xy[:,1],xy[:,0])%(2*np.pi)]
    angles=np.unique(np.round(angles,10))
    unit=np.column_stack([np.cos(angles),np.sin(angles)])
    rays=[LineString([(0,0),v*100]) for v in unit]
    rw,rc,rb,rt,rp=[radial_profile(p,rays) for p in [window,cavity,crown_base,toe,parent]]
    axis=np.max(abs(unit),axis=1)
    depth=rp*axis-25.30
    swell=(depth-depth.min())/np.ptp(depth)
    x,y=(unit*rc[:,None]).T
    at_seats=sum(np.exp(-((y-s)/9.25)**4) for s in STATIONS)*(abs(x)>36)
    at_flex=1.95*np.exp(-(x/17)**4)*(y<-37)
    bulge=(2.90*at_seats+at_flex)/axis
    outer=np.maximum.reduce([rb+(1.3+4.3*swell)/axis,rc+2.85,rc+2.35+bulge])
    crest=9.55+2.45*swell
    # Each seat has a locally thicker hem around its steel-tab entry.
    datum=rt+.90*at_seats/axis
    bands=[(rw,6.86),(rc,6.86),(rc,BOARD_FACE),(datum,BOARD_FACE)]
    # Elliptical section starts tangent to the PCB and meets the wave at its
    # widest shoulder. The entire side is sculpted, including the last millimetre.
    for a in np.linspace(0,np.pi/2,33)[1:]:
        bands.append((datum+(outer-datum)*np.sin(a), BOARD_FACE+(6.91-BOARD_FACE)*(1-np.cos(a))))
    bands.extend([(outer-.10,7.58),(outer-.43,8.06)])
    for t in np.linspace(.96,.02,32):
        bands.append((rw+(outer-.43-rw)*t,7.86+(crest-7.86)*np.sin(np.pi*t)**.78+.20*t))
    bands.extend([(rw+.07,7.72),(rw,7.52)])
    n=len(unit)
    vertices=np.vstack([np.column_stack((unit*r[:,None],np.broadcast_to(z,n))) for r,z in bands])
    faces=[]
    for k in range(len(bands)):
        kn=(k+1)%len(bands)
        for i in range(n):
            j=(i+1)%n
            faces.extend([(k*n+i,k*n+j,kn*n+j),(k*n+i,kn*n+j,kn*n+i)])
    mesh=trimesh.Trimesh(vertices,faces,process=False)
    if mesh.volume<0:mesh.invert()
    return m.Manifold(m.Mesh(np.float32(mesh.vertices),np.uint32(mesh.faces)))

def sculpted_frame():
    body=sculpted_shell()
    cuts=[block(-12.6,-43.96,0,12.6,-40.7,6.69)]
    for side in (-1,1):
        for y in STATIONS:
            def pocket(a,b,c,d,e,f):
                x0,x1=sorted([a*side,d*side])
                return block(x0,y+b,c,x1,y+e,f)
            cuts.extend([pocket(37.40,-3.37,0,40.10,3.37,2.05),
                         pocket(37.53,-3.22,2.03,39.97,3.22,2.27),
                         pocket(31,-1.68,2.75,40.97,1.68,4.98),
                         pocket(34,-5.8,0,37.93,5.8,6.855)])
    return body-combine(cuts)

def main():
    report=json.loads((PREVIOUS/'checks/nominal-fit-r1.json').read_text())
    report['frames']={}
    active=box(-35.965,-35.965,35.965,35.965)
    obstacles={'glass_removal':prism(GLASS,-25,6.21),'pcb':block(-40,-123.765,-1,40,40,BOARD_FACE)}
    for dx in [-.22,.22]:
        for dy in [-.22,.22]:
            obstacles[f'pixels_at_registration_{dx}_{dy}']=prism(translate(active,dx,dy),6.21,17)
    for i,item in enumerate(report['locations']):
        x,y,z=item['strike']
        obstacles[f'tab_{i}']=block(x-1,y-3,1.6,x+1,y+3,2.27)
        mx,my,mz=item['magnet']
        # Maximum catalog diameter and height, in the side-loading path, with the frame off.
        x0,x1=sorted([np.sign(mx)*32,mx])
        disk=m.Manifold.cylinder(2.10,1.55,1.55,100)
        obstacles[f'magnet_insertion_{i}']=m.Manifold.batch_hull([disk.translate((x0,my,mz)),disk.translate((x1,my,mz))])
    for name,part in [('flat',flat_frame()),('sculpted',sculpted_frame())]:
        hits={key:round(abs((part^solid).volume()),7) for key,solid in obstacles.items()}
        assert max(hits.values())<.00001,(name,hits)
        bounds=np.array(part.bounding_box()).reshape(2,3)
        if name=='sculpted':
            # A continuous exterior at print-first-layer height around the optical opening,
            # including all four seats and the lower flex tunnel.
            near=part.slice(BOARD_FACE+.015)
            contours=near.to_polygons()
            shell=[Polygon(loop) for loop in contours]
            assert len(shell)==2 and all(p.contains(Polygon([(-1,-1),(1,-1),(1,1),(-1,1)])) for p in shell),len(shell)
            assert abs(bounds[0,2]-BOARD_FACE)<1e-5
        export(part,ROOT/'cad'/f'LAB-40-{name}-mounted-r2.stl')
        bed=part.rotate((180,0,0)) if name=='flat' else part
        export(bed.translate((0,0,-bed.bounding_box()[2])),ROOT/'print'/f'LAB-40-{name}-P1S-r2.stl')
        record=dict(bounds=bounds.round(4).tolist(),dimensions=np.ptp(bounds,axis=0).round(3).tolist(),
                    volume_mm3=round(part.volume(),1),intersections_mm3=hits)
        if name=='flat':
            record.update(window_radius_mm=WINDOW_RADIUS,window_width_mm=2*WINDOW_HALF)
        else:
            record.update(nominal_skirt_gap_mm=round(bounds[0,2]-BOARD_FACE,4),continuous_bottom_perimeter=True)
        report['frames'][name]=record
    (ROOT/'checks/nominal-fit-r2.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['frames'],indent=2))

if __name__=='__main__':main()
