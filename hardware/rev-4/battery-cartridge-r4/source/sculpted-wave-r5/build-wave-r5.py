"""Continuous soft wave around the 4-inch LCD. XY at active centre; PCB face Z=1.60 mm."""
from pathlib import Path
import runpy,json
import numpy as np
import trimesh
import manifold3d as m
from shapely import Polygon,LineString,box
from shapely.affinity import translate
root=Path(__file__).resolve().parent
r1=root.with_name('swap-frames-r1')
parent=runpy.run_path(str(r1/'build-frames-r1.py'))
glass=parent['GLASS']; block=parent['block']; prism=parent['prism']
stations=parent['Y_STATIONS']
def periodic_gaussian(x,sigma):
    f=np.fft.rfftfreq(len(x))
    return np.fft.irfft(np.fft.rfft(x,axis=0)*np.exp(-2*(np.pi*sigma*f)**2)[:,None],n=len(x),axis=0)

def outline():
    points=np.array(json.loads((r1/'references/frosted-wave-parent-outline-r1.json').read_text()))
    points=np.column_stack(((points[:,0]-37)*1.315,(37.06-points[:,1])*1.3-4.9))
    loop=LineString(np.vstack((points,points[0])))
    n=1280
    even=np.array([loop.interpolate(i/n,normalized=True).coords[0] for i in range(n)])
    smooth=periodic_gaussian(even,.85*n/loop.length)
    wide=periodic_gaussian(smooth,6.2*n/loop.length)
    tangent=np.roll(smooth,-1,axis=0)-np.roll(smooth,1,axis=0)
    normal=np.column_stack((tangent[:,1],-tangent[:,0]))
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    if np.mean((smooth*normal).sum(axis=1))<0:normal*=-1
    displacement=((smooth-wide)*normal).sum(axis=1)
    weights=.5+.5*np.tanh((displacement-.25)/.77)
    theta=np.arctan2(smooth[:,1],smooth[:,0])%(2*np.pi)
    return Polygon(smooth),theta,weights

def radial(poly,rays):
    return np.array([np.hypot(p.x,p.y) for p in poly.exterior.intersection(rays)])

def build():
    circle,angular,weight=outline()
    aperture=box(-35.615,-35.615,35.615,35.615).buffer(.85,quad_segs=32)
    # Round even the concealed transitions at the cable exit.
    cavity=glass.buffer(.6,quad_segs=30).union(box(-12.6,-43.96,12.6,-39.0))
    cavity=cavity.buffer(2.2,quad_segs=24).buffer(-2.2,quad_segs=24)
    angles=np.arange(1024)*2*np.pi/1024
    rays=[LineString([(0,0),(100*np.cos(a),100*np.sin(a))]) for a in angles]
    unit=np.column_stack((np.cos(angles),np.sin(angles)))
    ri,rv,ro=[radial(p,rays) for p in (aperture,cavity,circle)]
    wave=np.interp(angles,angular,weight,period=2*np.pi)
    cos_side=np.max(abs(unit),axis=1)
    px,py=(unit*rv[:,None]).T
    # Broad round corner envelopes let the soft outer roll pass the square glass corners.
    # Blend them into the parent curve only around each corner, keeping its side waves.
    corner_guard=box(-35.8,-39.9,35.8,35.8).buffer(7.15,quad_segs=48)
    rg=radial(corner_guard,rays)
    corners=1/(1+np.exp(-(np.minimum(abs(px),abs(py+2))-27)/1.5))
    ro+=corners*.72*np.logaddexp(0,(rg-ro)/.72)
    # Give the lower, concealed rim its own large corner radius, blending it
    # into the straight magnetic lands before either seat starts.
    inner_corner=box(-34.615,-38.765,34.615,34.615).buffer(4.60,quad_segs=48)
    rv+=corners*np.maximum(radial(inner_corner,rays)-rv,0)
    seats=sum(np.exp(-((py-y)/8.4)**2) for y in stations)*(abs(px)>36)
    # Keep a rounded wall around the glass even at a minimum in the reference outline.
    # The cable exit stays square inside. At the keypad edge, blend its two
    # outer shoulders into the neighbouring wave with zero slope and curvature at each end.
    # This guide shapes only the outer surface. rv still defines the cable clearance.
    x=np.linspace(-20.3,20.3,321)
    t=np.clip((np.abs(x)-12.7)/(20.3-12.7),0,1)
    ease=t**3*(10-15*t+6*t*t)
    slot_end=-43.96
    panel_end=glass.bounds[1]-.6
    y=slot_end+(panel_end-slot_end)*ease
    lip=Polygon([*zip(x,y),(x[-1],-40),(x[0],-40)])
    exterior_guard=radial(cavity.union(lip),rays)
    ro+=.52*np.logaddexp(0,(exterior_guard+2.4/cos_side-ro)/.52)
    land=rv+.78/cos_side
    # The upper silhouette drapes outward toward the PCB. Only the last small
    # toe radius returns inward. The shallower relief is concentrated in the valleys.
    shoulder=ro-.80/cos_side
    foot=ro+(.16+.29*(1-wave))/cos_side
    toe_round=(.37+.10*wave)/cos_side
    heel_z=1.60+.055+(.48*(1-wave))*(1-.4*seats)
    shoulder_z=6.24+.42*wave
    crown_z=9.70+1.78*wave
    crest=ri+.52*(shoulder-ri)
    def profile(shoulder,foot,crest,lower_handle,upper_handle):
        bands=[(ri,6.86),(rv,6.86)]
        for a in np.linspace(0,np.pi/2,9):
            bands.append((rv+.23*(1-np.cos(a)),1.83-.23*np.sin(a)))
        bands.append((land,1.60))
        def cubic(a,b,c,d,steps):
            for t in np.arange(1,steps+1)/steps:
                bands.append(tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in (0,1)))
        # The underside fills the recess. Its visible lowest tangent tracks the
        # wave, up to half a millimetre above the PCB, around a continuous hidden land.
        lower=foot-toe_round
        delta=heel_z-1.6

        cubic((land,1.60),(land+.37*(lower-land),1.60),(lower-.46/cos_side,heel_z),(lower,heel_z),10)
        radius_z=.48
        for a in np.linspace(0,np.pi/2,12)[1:]:
            bands.append((lower+toe_round*np.sin(a),heel_z+radius_z*(1-np.cos(a))))
        # No inward waist or overhanging belly in the visible wall. The cross
        # section widens monotonically from shoulder to foot, with a tangent blend.
        ztoe=heel_z+radius_z
        cubic((foot,ztoe),(foot,ztoe+1.56),(shoulder+lower_handle,shoulder_z-.98),(shoulder,shoulder_z),25)
        cubic((shoulder,shoulder_z),(shoulder-upper_handle,shoulder_z+1.72),
              (crest+.36*(shoulder-crest),crown_z),(crest,crown_z),22)
        cubic((crest,crown_z),(crest-.46*(crest-ri),crown_z),(ri,8.58),(ri,7.50),22)
        return bands

    reference=profile(shoulder,foot,crest,.24/cos_side,.42/cos_side)
    # Reduce the peaks across the length of both side rails. The crown height,
    # end-to-end coordinates and tucked ribbon cavity keep their reference geometry.
    ux=np.abs(unit[:,0])
    lateral=np.clip((np.abs(px)-29)/8,0,1)
    lateral=lateral*lateral*(3-2*lateral)
    side_extent=shoulder*ux
    peak=.48*np.logaddexp(0,(side_extent-42.05)/.48)
    shoulder_side=shoulder-.54*peak/np.maximum(ux,.25)
    # Nearly vertical at mid-wall; the bottom finishes 0.40 mm inside the shoulder.
    # Retain the material behind the four blind magnet pockets.
    guard=(land+1.1/cos_side)*ux
    wall_y=shoulder*unit[:,1]
    pocket_weight=sum(np.exp(-((wall_y-y)/8.0)**4) for y in stations)*(np.abs(px)>36)
    guard+=np.maximum(0,42.57-guard)*pocket_weight
    corrected=shoulder_side*ux
    shoulder_side+=.10*np.logaddexp(0,(guard-corrected)/.10)/np.maximum(ux,.25)
    wall_setback=.40/np.maximum(ux,.4)
    foot_side=shoulder_side-wall_setback
    crown_side=np.minimum(crest,shoulder_side-.8/cos_side)
    adjusted=profile(shoulder_side,foot_side,crown_side,-.03/cos_side,.053/cos_side)
    assert len(reference)==len(adjusted)
    vertices=[]
    for (r0,z),(r1,_z) in zip(reference,adjusted):
        assert np.array_equal(z,_z)
        xy=unit*r0[:,None]
        xy[:,0]+=unit[:,0]*(r1-r0)*lateral
        vertices.append(np.column_stack((xy,np.broadcast_to(z,len(unit)))))
    n=len(unit)
    bands=reference
    v=np.vstack(vertices)
    faces=[]
    for k in range(len(bands)):
        kn=(k+1)%len(bands)
        for i in range(n):
            j=(i+1)%n;faces.extend([(k*n+i,k*n+j,kn*n+j),(k*n+i,kn*n+j,kn*n+i)])
    mesh=trimesh.Trimesh(v,faces,process=False)
    if mesh.volume<0:mesh.invert()
    body=m.Manifold(m.Mesh(np.float32(mesh.vertices),np.uint32(mesh.faces)))
    cuts=[]
    for sx in (-1,1):
        for y in stations:
            def pocket(a,b,c,d,e,f):
                x0,x1=sorted((sx*a,sx*d))
                return block(x0,y+b,c,x1,y+e,f)
            cuts.extend([pocket(37.40,-3.37,0,40.10,3.37,2.05),
                         pocket(37.53,-3.22,2.03,39.97,3.22,2.27),
                         pocket(31,-1.68,2.75,40.97,1.68,4.98),
                         pocket(34,-5.8,0,37.93,5.8,6.855)])
    return body-parent['combine'](cuts),[heel_z.min(),heel_z.max()]

def main():
    part,heel=build()
    targets=json.loads((r1/'checks/nominal-fit-r1.json').read_text())['locations']
    tests={'glass_removal':prism(glass,-25,6.21),'pcb':block(-40,-125,-1,40,40,1.6)}
    active=box(-35.965,-35.965,35.965,35.965)
    for dx in (-.22,.22):
        for dy in (-.22,.22):tests[f'pixels {dx} {dy}']=prism(translate(active,dx,dy),6.21,16)
    seats=[]
    for i,t in enumerate(targets):
        x,y,z=t['strike']; mx,my,mz=t['magnet']
        tests[f'strike {i}']=block(x-1,y-3,1.6,x+1,y+3,2.27)
        disc=m.Manifold.cylinder(2.10,1.55,1.55,96)
        tests[f'magnet insertion {i}']=m.Manifold.batch_hull([disc.translate((np.sign(mx)*32,my,mz)),disc.translate((mx,my,mz))])
        tab=m.CrossSection.square((2,6),True).translate((x,y))
        seats.append(round((part.slice(2.275)^tab).area(),2))
        # Material must keep the captured disc from escaping outwards.
        cap=block(41.06 if x>0 else -41.91,y-.42,2.88,41.91 if x>0 else -41.06,y+.42,4.64)
        assert abs((cap^part).volume()-cap.volume())<.001,(i,'blind pocket')
    hits={k:round(abs((part^s).volume()),7) for k,s in tests.items()}
    assert max(hits.values())<.00005 and min(seats)>7,(hits,seats)
    parent['export'](part,root/'cad/LAB-40-sculpted-wave-mounted-r5.stl')
    bounds=np.array(part.bounding_box()).reshape(2,3)
    assert np.ptp(bounds,axis=0)[0]<88.258, bounds
    result=dict(units='mm',bounds=bounds.round(3).tolist(),size=np.ptp(bounds,axis=0).round(3).tolist(),
        exposed_roll_reference_height_above_pcb=np.round(np.array(heel)-1.6,3).tolist(),bearing_plane_z=1.6,
        steel_bearing_area_mm2=seats,intersections_mm3=hits,volume_mm3=round(part.volume(),1))
    (root/'checks/mechanical-fit-r5.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)

if __name__=='__main__':main()
