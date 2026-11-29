"""Generate the sculpted shells. Arguments: V4 pack directory, output directory."""
import sys,json,runpy
from pathlib import Path
import numpy as np
import trimesh as tr
import manifold3d as m
pack,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
surf=runpy.run_path(str(Path(__file__).with_name('edge-relief-r2.py')))
prev=surf['recipe'](pack/'studies/jauch-landscape-lids-r1')
SEAM=surf['SEAM']

def load(path):
    mesh=tr.load_mesh(path,process=True)
    assert mesh.is_watertight and mesh.is_winding_consistent,path
    body=m.Manifold(m.Mesh(np.array(mesh.vertices,np.float32),np.array(mesh.faces,np.uint32)))
    assert body.status()==m.Error.NoError and len(body.decompose())==1,path
    return body

def save(body,path):
    shells=sorted(body.decompose(),key=lambda shell:abs(shell.volume()),reverse=True)
    assert all(abs(p.volume())<.0001 for p in shells[1:])
    mesh=shells[0].simplify(.00005).to_mesh()
    tr.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True).export(path)
    return load(path)

def perimeter():
    xy=[];normals=[]
    for k in range(4):
        a=k*np.pi/2
        corner=np.array([(1,1),(-1,1),(-1,-1),(1,-1)][k])*[28.1,45.4]
        arcs=np.linspace(a,a+np.pi/2,19,endpoint=False)
        v=np.c_[np.cos(arcs),np.sin(arcs)]
        xy.extend(corner+3.6*v);normals.extend(v)
        b=a+np.pi/2;n=np.array([np.cos(b),np.sin(b)])
        corner2=corner.copy()
        corner2[k%2]*=-1
        for t in np.arange(0,1,.005 if k%2 else .008):
            xy.append((1-t)*corner+t*corner2+3.6*n);normals.append(n)
    return np.array(xy),np.array(normals)

def ring_solid(layers):
    n=len(layers[0]);faces=[]
    for j in range(len(layers)):
        p=j*n+np.arange(n);q=((j+1)%len(layers))*n+np.arange(n)
        faces.extend(np.c_[p,np.roll(p,-1),np.roll(q,-1)])
        faces.extend(np.c_[p,np.roll(q,-1),q])
    mesh=tr.Trimesh(np.vstack(layers),faces,process=True)
    if mesh.volume<0:mesh.invert()
    body=m.Manifold(m.Mesh(np.array(mesh.vertices,np.float32),np.array(mesh.faces,np.uint32)))
    assert body.status()==m.Error.NoError and len(body.decompose())==1
    return body

def clearance_lip():
    # A rounded skirt slides over the original tray with 0.44 mm radial clearance.
    xy,normals=perimeter()
    g=surf['lobes'](*xy.T)
    f=surf['camera_fade'](*xy.T)
    e=surf['ease']
    outer=surf['offset_at_seam']('retrofit',g)*f-.10*(1-f)
    bottom=SEAM-(.66+2.52*g)*e((f-.60)/.40)+.26*(1-e((f-.45)/.55))
    inside=-.68+1.12*e(f/.55)
    rad=np.minimum(.28,(outer-.05-inside)*.40)
    layers=[]
    def ring(r,z):
        layers.append(np.c_[xy+normals*np.broadcast_to(r,len(g))[:,None],np.broadcast_to(z,len(g))])
    # Bury the join into the already displaced outer lid wall.
    ring(inside,SEAM+.82)
    ring(inside,bottom+rad)
    for a in np.linspace(0,np.pi/2,9)[1:]:ring(inside+rad*(1-np.cos(a)),bottom+rad*(1-np.sin(a)))
    ring(outer-rad-.05,bottom)
    for a in np.linspace(0,np.pi/2,9)[1:]:ring(outer-.05-rad+rad*np.sin(a),bottom+rad*(1-np.cos(a)))
    ring(outer-.035,np.maximum(SEAM-.04,bottom+rad+.02))
    ring(outer-.16,SEAM+.82)
    return ring_solid(layers)

baseline={p:load(pack/'mechanical'/f'jauch-{p}-v4.stl') for p in ('lid','tray','dummy')}


def sym_volume(a,b):
    return abs((a-b).volume())+abs((b-a).volume())

def below(a,z):
    return a.trim_by_plane((0,0,-1),-z)

def viewing_clearance(shell):
    # Conservative circular image cone from the perimeter of the modeled pupil.
    # Compare directly with the stock shell instead of assuming a lens FOV.
    lo,hi=15.,60.
    for _ in range(18):
        angle=(lo+hi)/2
        cone=m.Manifold.cylinder(22,1.13,1.13+22*np.tan(np.radians(angle)),192).translate((0,54.765,5.267))
        if (shell^cone).volume()>1e-5:hi=angle
        else:lo=angle
    return lo

stock_camera=viewing_clearance(baseline['lid']+baseline['tray'])

for kind in ['retrofit','matched']:
    parts={}
    for name in ('lid','tray'):
        if kind=='retrofit' and name=='tray':
            parts[name]=baseline[name];continue
        mesh=baseline[name].refine_to_length(.26 if kind=='matched' else .49)
        item=mesh.warp_batch(lambda p:surf['deform'](p,kind,prev,name)).simplify(.00008)
        if kind=='retrofit':item=(item+clearance_lip()).simplify(.00002)
        parts[name]=item
    for name in parts:
        if name=='tray' and kind=='retrofit':continue
        path=out/f'LAB-40-Jauch-{kind}-{name}-r2.stl'
        parts[name]=save(parts[name].simplify(.000015),path)
        print('built',kind,name,parts[name].num_tri(),flush=True)
    lid,tray=parts['lid'],parts['tray']
    bbox=np.array([s.bounding_box() for s in (lid,tray)])
    bounds=np.r_[bbox[:,:3].min(axis=0),bbox[:,3:].max(axis=0)]
    max_overlap=abs((lid^tray).volume())
    # The lid, including its nut towers, must release vertically after unscrewing.
    sweep=max(abs((lid.translate((0,0,float(z)))^tray).volume()) for z in [.05,.15,.35,.7,1.4,2.8,4.5,8.,12.])
    cell=max(abs((baseline['dummy']^p).volume()) for p in parts.values())
    plane=sym_volume(below(tray,1.25),below(baseline['tray'],1.25))
    # Check the two through mounts and two closure paths, including the captive nut seats.
    seat_checks=[]
    for x,y,r in [(0,44.2,2.36),(0,-45.4,2.36),(-21,44.4,2.74),(22,-44.4,2.74)]:
        # Nut devices terminate below z=9. The upper screw seats have a flat, protected face.
        tool=m.Manifold.cylinder(22 if x==0 else 9.0,r,r,72).translate((x,y,-.02))
        for n in parts:seat_checks.append(sym_volume(parts[n]^tool,baseline[n]^tool))
    # Compare every voxel of removed material analytically by Boolean volume against
    # the old internal cavity, defined by the lip/window/retainer surfaces of V4.
    stock_outer=baseline['lid']+baseline['tray']
    case=lid+tray
    # Interior of the rounded body is invariant except for its external 1.18 mm skin.
    # The shell's old entire internal air region can be reconstructed under the roof
    # by eroding the planar rounded rectangle to a 1.65 mm perimeter setback (inside the 1.25 mm sidewall).
    poly=m.CrossSection.square((63.4-7.2,98-7.2),True).offset(3.6-1.65,circular_segments=96)
    protected=poly.extrude(12.11)
    cavity_difference=sym_volume(protected^stock_outer,protected^case)
    metrics=dict(width_mm=round(bounds[3]-bounds[0],3),length_mm=round(bounds[4]-bounds[1],3),
        peak_above_pcb_mm=round(bounds[5],3),shell_overlap_mm3=round(max_overlap,6),
        worst_lift_overlap_mm3=round(sweep,6),max_cell_overlap_mm3=round(cell,6),
        pcb_face_difference_mm3=round(plane,6),internal_difference_mm3=round(cavity_difference,6),
        screw_seats_max_difference_mm3=round(max(seat_checks),6))
    camera=viewing_clearance(case)
    metrics['unobstructed_camera_half_angle_deg']=round(camera,3)
    metrics['v4_camera_reference_deg']=round(stock_camera,3)
    assert camera>=stock_camera-.065,(camera,stock_camera)
    if kind=='retrofit':
        metrics['skirt_clearance_mm']=.44
        t=np.linspace(-44,44,1001)
        metrics['max_drop_below_seam_mm']=round(.66+2.52*max(surf['lobes'](t*0+31.7,t).max(),surf['lobes'](t*0-31.7,t).max()),2)
    print(kind,metrics,flush=True)
    assert max_overlap<.035 and sweep<.04 and cell<.002 and plane<.02 and cavity_difference<.05 and max(seat_checks)<.015,metrics
    (out/f'LAB-40-Jauch-{kind}-fit-r2.json').write_text(json.dumps(metrics,indent=2)+'\n')
