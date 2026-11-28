"""Two interchangeable magnetic frames. Device coordinates in mm, origin at pixel centre,
front view with +Y up. Z=0 is rear copper. Print meshes include build orientation."""
import json
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh
from shapely import Polygon, LineString, box
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parent
REV4 = ROOT.parents[2]
CAD, PRINT = ROOT/'cad', ROOT/'print'
MI, MA = -35.965, 35.965
GLASS = box(-37.415, -41.565, 37.415, 37.415)
Y_STATIONS = (13.735, -25.265)
STEEL_X, MAGNET_X = 38.75, 39.42
SEAT_Z, POCKET_Z = 2.27, 2.75

def block(x0,y0,z0,x1,y1,z1):
    return m.Manifold.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))

def prism(shape,low,high):
    p=orient(shape,1)
    rings=[np.asarray(r.coords)[:-1] for r in [p.exterior,*p.interiors]]
    return m.CrossSection(rings,m.FillRule.NonZero).extrude(high-low).translate((0,0,low))

def from_stl(path):
    t=trimesh.load_mesh(path,process=True)
    return m.Manifold(m.Mesh(np.float32(t.vertices),np.uint32(t.faces)))

def export(part,path):
    assert part.status()==m.Error.NoError and len(part.decompose())==1, path
    data=part.to_mesh()
    t=trimesh.Trimesh(data.vert_properties[:,:3],data.tri_verts,process=True)
    assert t.is_volume and t.is_watertight and t.is_winding_consistent,path
    t.export(path)

def combine(parts):
    return m.Manifold.batch_boolean(parts,m.OpType.Add)

def low_squiggle():
    p=from_stl(REV4/'s31-r6/source/LAB-S31-40-squiggle-accessory-installed-r6.stl')
    return (p ^ block(-60,-60,7.5501,60,60,9)).translate((0,0,-.69))

def frosted_wave():
    # Sample the printed Opal contour on the same rays as the actual asymmetric panel.
    xy=json.loads((ROOT/'references/frosted-wave-parent-outline-r1.json').read_text())
    parent=Polygon([(x-37.0,37.06-y) for x,y in xy])
    cavity=GLASS.buffer(.60,quad_segs=24)
    window=box(-36.465,-36.465,36.465,36.465)
    base=box(-36.0,-40.15,36.0,36.0).buffer(4.0,quad_segs=20)
    angles=np.arange(720)*np.pi/360
    # Include the exact aperture and panel-cavity corner rays.
    extra=[np.arctan2(y,x)%(2*np.pi) for x,y in list(window.exterior.coords)[:-1]+list(GLASS.exterior.coords)[:-1]]
    angles=np.unique(np.round(np.r_[angles,extra],10))
    unit=np.column_stack((np.cos(angles),np.sin(angles)))
    rays=[LineString([(0,0),p*95]) for p in unit]
    def radii(poly):
        pts=poly.exterior.intersection(rays)
        return np.array([np.hypot(p.x,p.y) for p in pts])
    rw,rc,rb=radii(window),radii(cavity),radii(base)
    parent_flat=np.max(np.abs(unit),axis=1)
    depth=radii(parent)*parent_flat-25.30
    swell=(depth-depth.min())/(depth.max()-depth.min())
    ro=np.maximum(rb+(1.3+4.3*swell)/parent_flat,rc+2.85)
    # Blend the rigid seats into the sidewall; arch the lower wall over the flex.
    cx,cy=(unit*rc[:,None]).T
    local_width=sum(np.exp(-((cy-y)/9.25)**4) for y in Y_STATIONS)*(np.abs(cx)>36)
    apron=1.95*np.exp(-(cx/17)**4)*(cy<-37)
    haunch=(2.90*local_width+apron)/parent_flat
    ro=np.maximum(ro,rc+2.35+haunch)
    crest=9.55+2.45*swell
    # Follow a rolled section around the whole perimeter. Closed bottom shelf is
    # outside the glass. The narrow rim over the glass starts 0.65 mm above its face.
    bands=[(rw,6.86),(rc,6.86),(rc,2.55),(rc+.26,2.29),(rc+1.48+haunch,2.29),
           (rc+1.75+haunch,2.6),(rc+1.90+haunch,4.9),(ro-.72,5.78),(ro-.17,6.28),(ro,6.91),
           (ro-.10,7.58),(ro-.43,8.06)]
    for t in np.linspace(.96,.02,32):
        # Rolled shoulder grows higher and wider in the large lobes.
        z=7.86+(crest-7.86)*np.sin(np.pi*t)**.78+.20*t
        bands.append((rw+(ro-.43-rw)*t,z))
    bands.extend([(rw+.07,7.72),(rw,7.52)])
    vertices=np.vstack([np.column_stack((unit*r[:,None],np.broadcast_to(z,len(unit)))) for r,z in bands])
    n=len(unit);faces=[]
    for k in range(len(bands)):
        kn=(k+1)%len(bands)
        for i in range(n):
            j=(i+1)%n
            faces.extend([(k*n+i,k*n+j,kn*n+j),(k*n+i,kn*n+j,kn*n+i)])
    t=trimesh.Trimesh(vertices,faces,process=False)
    if t.volume<0:t.invert()
    body=m.Manifold(m.Mesh(np.float32(t.vertices),np.uint32(t.faces)))
    # Open the lower skirt over the actual folded display flex.
    return body-block(-12.6,-43.96,1.70,12.6,-40.7,6.69)

def apply_mount(face):
    shoes=[];cuts=[]
    for sx in (-1,1):
        for y in Y_STATIONS:
            def local(a,b,c,d,e,f):
                xa,xb=sorted((sx*a,sx*d))
                return block(xa,y+b,c,xb,y+e,f)
            foot=box(38.43,y-4.27,41.08,y+4.27).buffer(1.18,quad_segs=16)
            from shapely.affinity import scale
            shoes.append(prism(scale(foot,xfact=sx,origin=(0,0)),1.88,7.12))
            # Straight guide walls, no spring arm. Entry lead-in then locating pocket.
            cuts.extend([local(37.40,-3.37,1.7,40.10,3.37,2.05),
                         local(37.53,-3.22,2.03,39.97,3.22,SEAT_Z),
                         local(31.0,-1.68,POCKET_Z,40.97,1.68,4.98),
                         local(34,-5.8,1.7,37.93,5.8,6.855)])
    return combine([face,*shoes])-combine(cuts)

def disc(x,y):
    return m.Manifold.cylinder(2,1.5,1.5,80).translate((x,y,POCKET_Z))

def main():
    glass=prism(GLASS,4.75,6.21)
    # Continuous swept glass volume in accessory coordinates as the frame lifts.
    glass_sweep=prism(GLASS,-25,6.21)
    active=block(MI,MI,6.21,MA,MA,16)
    pcb=block(-40,-123.765,-1,40,40,1.60)
    strikes=[];magnets=[];locations=[]
    for side in (-1,1):
        for y in Y_STATIONS:
            x=side*STEEL_X
            strikes.append(block(x-1,y-3,1.77,x+1,y+3,SEAT_Z))
            magnets.append(disc(side*MAGNET_X,y))
            locations.append(dict(strike=[x,y,1.77],magnet=[side*MAGNET_X,y,POCKET_Z],strike_kicad=[101+x,68.235-y]))
    report={'units':'mm','locations':locations,'frames':{}}
    for name,face in [('flat',low_squiggle()),('sculpted',frosted_wave())]:
        part=apply_mount(face)
        # Measured checks use the actual finished solid, including all cuts.
        for obstacle in [glass,glass_sweep,active,pcb,*magnets,*strikes]:
            assert (part^obstacle).volume()<.0005,(name,(part^obstacle).volume())
        export(part,CAD/f'LAB-40-{name}-mounted-r1.stl')
        bed=part.rotate((180,0,0)) if name=='flat' else part
        bed=bed.translate((0,0,-bed.bounding_box()[2]))
        export(bed,PRINT/f'LAB-40-{name}-P1S-r1.stl')
        bounds=np.array(part.bounding_box()).reshape(2,3)
        report['frames'][name]=dict(bounds=bounds.round(4).tolist(),dimensions=np.ptp(bounds,axis=0).round(3).tolist(),
              volume_mm3=round(part.volume(),1),single_closed_solid=True,glass_vertical_removal_sweep_mm3=0,
              glass_volume_collision_mm3=0,active_square_occlusion_mm2=0)
    (ROOT/'checks/nominal-fit-r1.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['frames'],indent=2))

if __name__=='__main__':main()
