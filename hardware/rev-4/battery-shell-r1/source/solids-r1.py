"""Generate printable shells, inert gauges and the board-relative service-bay models.
Local XY is the rear view in mm, (0,0) is native (101,123). Rear PCB datum is Z=0.
"""
from pathlib import Path
import runpy,sys,json,math
import numpy as np
import manifold3d as m
import trimesh as tm
root=Path(__file__).resolve().parents[1]
repo=root.parents[2]
cad=root/'mechanical'; pr=root/'print'
fits={}
arrays=runpy.run_path(str(repo/'hardware/rev-2/print/make-print-v9b.py'))['printable_arrays']
def rounded(w,h,r):
    return m.CrossSection.square((w-2*r,h-2*r),True).offset(r,circular_segments=56)
def rect(x,y,w,h,z,top,r=.15):
    return rounded(w,h,r).extrude(top-z).translate((x,y,z))
def cylinder(x,y,z,top,r1,r2=None):
    return m.Manifold.cylinder(top-z,r1,r1 if r2 is None else r2,72).translate((x,y,z))
def join(shapes):return m.Manifold.batch_boolean(shapes,m.OpType.Add)
def skin(d):return rounded(63.4-2*d,98-2*d,3.6-d)
def loft(rows):
    layers=[]
    for (z0,d0),(z1,d1) in zip(rows,rows[1:]):
        # A shallow planar bevel with two small tangent transitions.
        a=skin(d0).extrude(.001).translate((0,0,z0));b=skin(d1).extrude(.001).translate((0,0,z1-.001))
        layers.append(m.Manifold.batch_hull([a,b]))
    return join(layers)
def save(folder,name,solid,one=True):
    assert solid.status()==m.Error.NoError and (not one or len(solid.decompose())==1),name
    verts,faces=arrays(solid);mesh=tm.Trimesh(verts,faces,process=False)
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,name
    mesh.export(folder/f'LAB-40-{name}-r1.stl')
def native(n,s,one=True):save(cad,n,s,one)
def printable(n,s):
    a,b,c,d,e,f=s.bounding_box()
    save(pr,n,s.translate((-(a+d)/2,-(b+e)/2,-c)))
top=11.30; ceiling=10.10; cell_z=.40
shell=loft([(.05,0),(9.68,0),(9.92,.09),(11.15,1.32),(11.30,1.66)])
shell-=loft([(-.05,1.2),(9.47,1.2),(10.10,1.83)])
screws=[];mounts=[(0,44.2),(0,-45.4)]
for x,y in mounts:
    lip=m.CrossSection.batch_hull([m.CrossSection.circle(2.57,72).translate((x,y)),
        m.CrossSection.circle(1.28,60).translate((x,math.copysign(47.5,y)))])
    boss=lip.extrude(10.06).translate((0,0,.05))
    bore=cylinder(x,y,-.1,2.5,1.90)+cylinder(x,y,2.498,11.32,.99)
    bore+=cylinder(x,y,10.74,11.35,.99,1.60)
    shell=(shell+boss)-bore
    screw=cylinder(x,y,1.25,10.56,.8)+cylinder(x,y,10.55,11.25,.8,1.5)
    for angle in (0,90):screw-=m.Manifold.cube((1.7,.31,.46),True).rotate((0,0,angle)).translate((x,y,11.14))
    screws.append(screw)
native('mounted-screws',join(screws),False)
# S2B side-entry drawing and KiCad Fab geometry. The matching plug points left in rear view.
cx,cy=-9,-43.25
housing=rect(cx-.60,cy,7.60,7.90,.05,5.55,.12)
housing-=rect(cx-1.95,cy,6.95,5.35,.78,4.81,.10)
housing-=rect(cx+3,cy,2.80,6.15,.04,5.56,.05)
native('PH-socket-body',housing)
pins=[];tails=[]
for s in (-1,1):
    pins.append(rect(cx-.5,cy+s,3.9,.50,2.65,3.15))
    tails.append(rect(cx+2.65,cy+s,2.95,.72,.06,.31))
    tails.append(rect(cx-2.90,cy+s*3.35,3.35,.87,.06,.31))
native('PH-socket-metal',join(pins+tails),False)
plug=rect(cx-4.85,cy,6.10,4.55,.94,4.49,.18)
for s in (-1,1):
    plug-=rect(cx-2.5,cy+s,3.60,.70,2.50,3.30)
native('PH-mated-plug',plug)
# Save a portable local dimensional housing + contact model for KiCad as the
# Debian model library omits this exact SMT variant. KiCad VRML uses 0.1 inch.
local=(housing+join(pins+tails)).translate((-cx,-cy,-.05))
# At J905, KiCad pad1 is rear-local (+2.85,+1). In library RH coordinates pad1=(-1,+2.85).
# local(x,y)= (library_y,-library_x); invert by rotating +90 degrees.
local=local.rotate((0,0,90))
mesh=local.to_mesh();v=np.asarray(mesh.vert_properties)[:,:3]/2.54
shapes=root/'electrical/shell-r1.3dshapes';shapes.mkdir(exist_ok=True)
(shapes/'S2B-PH-SM4-envelope-r1.wrl').write_text('#VRML V2.0 utf8\nShape { appearance Appearance { material Material { diffuseColor 0.85 0.83 0.76 } } geometry IndexedFaceSet { coord Coordinate { point [\n'+''.join('%.6f %.6f %.6f,\n'%tuple(row) for row in v)+'] } coordIndex [\n'+''.join('%d,%d,%d,-1,\n'%tuple(row) for row in mesh.tri_verts)+'] } }\n')
def smooth(pts):
    p=np.array(pts,dtype=float)
    for _ in range(2):
        blend=np.stack((.75*p[:-1]+.25*p[1:],.25*p[:-1]+.75*p[1:]),axis=1).reshape(-1,3)
        p=np.vstack([p[0],blend,p[-1]])
    return p
def tube(p,r):
    p=np.asarray(p);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    side=np.cross(t,np.array([0,0,1.]));side/=np.linalg.norm(side,axis=1)[:,None]
    up=np.cross(t,side);n=12;angle=np.arange(n)*2*math.pi/n
    verts=(p[:,None,:]+r*(side[:,None,:]*np.cos(angle)[None,:,None]+up[:,None,:]*np.sin(angle)[None,:,None])).reshape(-1,3)
    faces=[]
    for j in range(len(p)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.extend([(a,b,b+n),(a,b+n,a+n)])
    for i in range(1,n-1):
        f=(len(p)-1)*n;faces.extend([(0,i+1,i),(f,f+i,f+i+1)])
    return m.Manifold(m.Mesh(verts.astype('float32'),np.array(faces,dtype='uint32')))
def paired_path(center,sign,start=None):
    p=smooth(center)
    d=np.gradient(p[:,:2],axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
    p[:,:2]+=sign*np.column_stack((-d[:,1],d[:,0]))
    if start is not None:p=np.vstack([smooth([start,*p[:2]])[:-1],p[1:]])
    return p
for tag,w,l,t,y in [('Jauch',59.5,78.5,7.9,1.5),('Adafruit328',50.5,62.5,8.1,8)]:
    # All guides are outside the maximum laminate envelope and attached to the lid.
    # The pouch itself is restrained by board-side adhesive.
    cover=shell
    if tag=='Adafruit328':
        for s in (-1,1):
            for yy in (y-5,y+15):
                guide=rect(s*(w/2+1.68),yy,1.6,6,3.0,10.13,.55)
                cover+=guide
    else:
        for xx in (-15,15):
            cover+=rect(xx,y+l/2+1.47,6,1.5,3.2,10.13,.5)
    gauge=rect(0,y,w,l,cell_z,cell_z+t,.85)
    native(tag+'-cover',cover);printable(tag+'-cover-print',cover.rotate((180,0,0)))
    native(tag+'-gauge',gauge);printable(tag+'-dummy-print',gauge)
    # Sideways taped lead on #328 forms one relaxed loop in the free end bay.
    if tag=='Adafruit328':
        center=[(0,-20.4,9.16),(19,-21.3,9.16),(26,-24.8,9.45),(27,-28,4.4),(24.1,-32.2,4.1),(21,-33.1,4.1),(15,-32.4,4.1),(7,-31.5,4.1),(-5,-32.8,4.1),(-18,-33.4,4.1),(-25.5,-36.6,3.8),(-26,-42.8,3),(-22.6,-43.25,2.88),(-16.8,-43.25,2.88)]
    else:
        center=[(6,-40.18,7.85),(16,-40.27,7.85),(22,-40.3,7.4),(23.8,-43.5,6.2),(20.8,-45.6,5.4),(14,-45.4,4.6),(7.4,-42.5,4.8),(3,-40.25,5.0),(0,-39.65,5.2),(-6,-42.8,7.4),(-18.6,-41.8,7.15),(-24,-40.1,6.5),(-26,-43.35,4.6),(-23.3,-43.25,2.88),(-16.8,-43.25,2.88)]
    wires=[];lengths={};sleeves=[]
    for s,color in [(1,'red'),(-1,'black')]:
        start=((-6.4 if s==1 else 6.4),-34,4.7) if tag=='Jauch' else None
        p=paired_path(center,s)
        if tag=='Jauch':
            # Start at the protected cable exit. Keep the two approaches on
            # different planes before they become a paired service loop.
            start=[(-6.4,-38.55,4.7),(-6.34,-38.58,8.75),(-4.6,-38.55,8.85),(-2,-39.1,8.75),(2,-38.98,8.4)] if s==1 else [(6.4,-38.36,4.7),(8.8,-39.6,5.35),(10.5,-41.05,7.3)]
            if s==-1:p=p[np.flatnonzero(p[:,0]>11)[0]:]
            p=np.vstack([smooth([*start,*p[:2]])[:-1],p[1:]])
        wire=tube(p,.68 if tag=='Jauch' else .50)
        if tag=='Jauch':
            # Maximum 2.1 x 8 mm insulated micro-weld transitions, one per wire.
            # The final harness is specified to an assembler; PH crimps take AWG24.
            dd=np.linalg.norm(np.diff(p,axis=0),axis=1);arc=np.r_[0,np.cumsum(dd)]
            nearpt=(12.,-38.85,7.85) if s==1 else (-13.5,-41.0,7.2)
            at=arc[np.linalg.norm(p-np.asarray(nearpt),axis=1).argmin()]
            span=np.linspace(at-4,at+4,14)
            segment=np.column_stack([np.interp(span,arc,p[:,i]) for i in range(3)])
            sleeves.append(tube(segment,1.05))
            lengths[color+'_splice_center_from_cell']=round(float(at),2)
        wires.append(wire);lengths[color]=round(float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()),2)
        native(tag+'-'+color+'-lead',wire)
    # Leads attach to the case-independent sensor. The 0.3 mm film and its tails
    # run on the flat pouch face, with a short return to the board-mounted lands.
    ntcy=y-l/2+10
    # 103JT-025 lies flat, 25 mm overall, including its 5 mm terminal end.
    # Two pre-attached flexible sensor leads extend from its terminals to the PCB.
    terminal_y=ntcy-5.6
    surface=cell_z+t
    sensor=rect(-4.7,terminal_y,20.0,3.6,surface+.03,surface+.53)
    for offset in (-.90,.90):
        sensor+=rect(-17.15,terminal_y+offset,5,.40,surface+.04,surface+.22,.06)
    native(tag+'-sensor',sensor,False)

    tails=[]
    for i,xx in enumerate([5.5,8.8]):
        x=-19.7+i*1.4
        if tag=='Jauch':
            lane=-29.25+i*.55; yy=-38.55-i*.36
            ctrl=[(x,ntcy-5.6,cell_z+t+.19),(x,y-l/2-1.25,cell_z+t+.35),(lane,-38.65,8.8),(lane,-39.4,7.5),(lane,-40.3,2.0),(lane,-39.6,.65),(-25,yy,.60),(-16,yy,.60),(0,yy,.60),(xx,yy,.60),(xx,-41,.23)]
        else:
            ctrl=[(x,ntcy-5.6,cell_z+t+.19),(x,y-l/2-1.4,cell_z+t+.38),(x,-27,8.3),(x,-28.5,4.5),(x,-29.5,.60),(-13,-29.3-i*.55,.55),(xx,-30.0-i*.55,.52),(xx,-41,.23)]
        start_y=terminal_y+(.9 if i else -.9)
        ctrl=[(-19.45,start_y,surface+.19),(-20.40+i*1.9,start_y-.60,surface+.22),*ctrl[1:]]
        p=smooth(ctrl)
        tails.append(tube(p,.16))
    native(tag+'-sensor-tails',join(tails),False)
    if sleeves:native(tag+'-insulated-splices',join(sleeves),False)
    items={'cell':gauge,'header':housing,'plug':plug,'sensor':sensor,'sensor_tails':join(tails),'power_leads':join(wires),'screws':join(screws)}
    if sleeves:items['insulated_splices']=join(sleeves)
    hits={n:round((cover^g).volume(),6) for n,g in items.items()}
    fits[tag]={'pcb_to_outer_face_mm':top,'seat_plane_mm':.05,'pouch_envelope_mm':[w,l,t],'max_cell_to_roof_mm':round(ceiling-cell_z-t,2),'centerline_mm':lengths,'cover_interference_mm3':hits,'lead_to_lead_mm3':round((wires[0]^wires[1]).volume(),5)}
    fits[tag]['lead_to_header_mm3']=round((housing^join(wires)).volume(),4)
    fits[tag]['lead_to_sensor_tails_mm3']=round((join(wires)^join(tails)).volume(),4)
    fits[tag]['lead_to_gauge_mm3']=round((join(wires)^gauge).volume(),4)
    if sleeves:
        fits[tag]['splice_to_other_lead_mm3']=round(sum((v^q).volume() for v,q in zip(sleeves,wires[::-1])),4)
        fits[tag]['splice_to_pouch_socket_mm3']=round((join(sleeves)^(gauge+housing)).volume(),4)
    posts=join([cylinder(px,py,0,2.5,1.65) for px,py in mounts])
    travel=m.Manifold.batch_hull([plug,plug.translate((-7,0,0))])
    fits[tag]['plug_7mm_withdrawal_to_cell_posts_mm3']=round((travel^(gauge+posts)).volume(),5)
    fits[tag]['sensor_tails_to_pouch_mm3']=round((join(tails)^gauge).volume(),5)
    fits[tag]['wire_to_posts_mm3']=round(((join(tails)+join(wires))^posts).volume(),5)
    if sleeves:fits[tag]['splice_to_sensor_tails_mm3']=round((join(sleeves)^join(tails)).volume(),5)
    for field,value in fits[tag].items():
        if field.endswith('_mm3'):
            entries=value.values() if isinstance(value,dict) else [value]
            assert all(abs(v)<1e-4 for v in entries),(tag,field,value)
    print(tag,fits[tag],flush=True)
(root/'validation/fit-r1.json').write_text(json.dumps(fits,indent=2)+'\n')
