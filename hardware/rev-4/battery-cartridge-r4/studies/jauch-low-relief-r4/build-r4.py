"""Generate both matched packs and test the finished STL exports. Args: V4 pack dir, output dir."""
from pathlib import Path
import json,runpy,sys
import numpy as np
import trimesh
import manifold3d as m

pack,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
surface=runpy.run_path(str(Path(__file__).with_name('surface-r4.py')))
r2=runpy.run_path(str(pack/'studies/jauch-edge-wrap-r2/edge-relief-r2.py'))
r1=r2['recipe'](pack/'studies/jauch-landscape-lids-r1')
top,base=13.30,.05
uppers=((0,44.2),(0,-45.4))
lowers=((-21,44.4),(22,-44.4))

def load(path):
    geom=trimesh.load_mesh(path,process=True)
    assert geom.is_watertight and geom.is_winding_consistent,path
    solid=m.Manifold(m.Mesh(np.asarray(geom.vertices,np.float32),np.asarray(geom.faces,np.uint32)))
    assert solid.status()==m.Error.NoError and len(solid.decompose())==1,path
    return solid

def export(solid,path):
    mesh=solid.simplify(.00007).to_mesh()
    geom=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True)
    geom.update_faces(geom.area_faces>0)
    geom.export(path)
    return load(path)

def turned(x,y,z0,z1,r0,r1):
    return m.Manifold.cylinder(z1-z0,r0,r1,96).translate((x,y,z0))

def camera_angle(case):
    lo,hi=15.,60.
    for _ in range(18):
        a=(lo+hi)/2
        cone=turned(0,54.765,5.267,27.267,1.13,1.13+22*np.tan(np.radians(a)))
        if (case^cone).volume()>1e-5:hi=a
        else:lo=a
    return lo

def screw_voids(part):
    tools=[]
    for x,y in (uppers if part=='lid' else lowers):
        if part=='lid':
            # 3.00 mm head, 90° bearing cone. Extend the mathematical cone
            # above the face for a clean boolean at the surface.
            tools += [turned(x,y,9.9,12.8,.99,.99),
                      turned(x,y,12.79,13.45,.99,1.65)]
        else:
            tools += [turned(x,y,-.1,.85,2.05,1.10),
                      turned(x,y,.849,4.85,1.10,1.10)]
    return m.Manifold.batch_boolean(tools,m.OpType.Add)

def screw_fit(parts):
    result=[]
    for part,centres,radius,shaft,face,direction in (
        ('lid',uppers,1.5,.8,top,1),('tray',lowers,1.9,1.,base,-1)):
        for x,y in centres:
            # Sample the actual ring and the conical seating surface on the exported STL.
            edge_errors=[];seat_errors=[]
            for a in np.linspace(0,2*np.pi,96,endpoint=False):
                for r,errors,want in ((radius+.06,edge_errors,face),
                                      ((radius+shaft)/2,seat_errors,face-direction*(radius-(radius+shaft)/2))):
                    sx,sy=x+r*np.cos(a),y+r*np.sin(a)
                    hit=parts[part].ray_cast((sx,sy,face+direction*4),(sx,sy,face-direction*2))
                    assert hit,(part,x,y,r)
                    errors.append(abs(hit[0].position[2]-want))
            result.append(dict(part=part,xy_mm=[x,y],screw_face_z_mm=face,ring_error_mm=round(max(edge_errors),4),seat_error_mm=round(max(seat_errors),4)))
    return result

stock={p:load(pack/'mechanical'/f'jauch-{p}-v4.stl') for p in ('lid','tray','dummy')}
blanks={p:stock[p] for p in ('lid','tray')}
for x,y in uppers:
    # Use the adjacent screw-free patch from the same straight end shoulder
    # to close the old countersink before machining the flush replacement.
    donor=stock['lid'].translate((5,0,0))
    blanks['lid']+=donor^turned(x,y,12.08,13.32,1.75,1.75)
for x,y in lowers:
    blanks['tray']+=turned(x,y,base,1.22,2.10,2.10)
baseline_half_angle=camera_angle(stock['lid']+stock['tray'])
for style in ('hills','dunes'):
    parts={}
    for part in ('lid','tray'):
        mesh=blanks[part].refine_to_length(.30)
        body=mesh.warp_batch(lambda p:surface['deform'](p,style,part,r2,r1))-screw_voids(part)
        parts[part]=export(body,out/f'LAB-40-Jauch-{style}-{part}-r4.stl')
        print(style,part,parts[part].num_tri(),flush=True)
    lid,tray=parts['lid'],parts['tray']
    case=lid+tray
    report=dict(peak_above_pcb_mm=round(case.bounding_box()[5],3),
                relief_above_lid_plane_mm=round(case.bounding_box()[5]-top,3),
                assembled_overlap_mm3=round(abs((lid^tray).volume()),6),
                worst_lift_overlap_mm3=round(max(abs((lid.translate((0,0,z))^tray).volume()) for z in (.05,.15,.35,.7,1.4,2.8,4.5,8,12)),6),
                pouch_overlap_mm3=round(abs((case^stock['dummy']).volume()),6),
                clear_camera_half_angle_deg=round(camera_angle(case),3),
                stock_camera_reference_deg=round(baseline_half_angle,3),screws=screw_fit(parts))
    print(style,report,flush=True)
    assert report['pouch_overlap_mm3']<.0002 and report['assembled_overlap_mm3']<.001 and report['worst_lift_overlap_mm3']<.001
    assert report['clear_camera_half_angle_deg']>baseline_half_angle-.06
    assert max(max(s['ring_error_mm'],s['seat_error_mm']) for s in report['screws'])<.01
    (out/f'LAB-40-Jauch-{style}-fit-r4.json').write_text(json.dumps(report,indent=2)+'\n')
