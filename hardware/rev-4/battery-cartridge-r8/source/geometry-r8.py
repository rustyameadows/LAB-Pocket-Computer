"""Build and check R8 from the exact R7 shell solids. All coordinates are mm."""
import argparse
import hashlib
import json
import math
import runpy
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

M = md.Manifold
MOUNT_Y = (44.2, -45.4)
SEAT = {'standard': 11.30, 'slim': 9.55}
CAP_LENGTH = 28.0
CAP_WIDTH = 5.0
HALF_SPINE = (CAP_LENGTH - CAP_WIDTH) / 2
CAP_HEIGHT = 2.85
CLEARANCE = .18
RIM_HEIGHT = .56
SCREW_RELIEF = .32

def stadium(half_spine, levels):
    """Closed capsule shell from (Z, end radius) sections with identical correspondence."""
    verts = []
    for z, radius in levels:
        for center, start in ((half_spine, -90), (-half_spine, 90)):
            for t in np.linspace(start, start + 180, 49):
                a = math.radians(t)
                verts.append((center + radius*math.cos(a), radius*math.sin(a), z))
    n = 98
    faces = []
    for ring in range(len(levels)-1):
        lo, hi = ring*n, (ring+1)*n
        for i in range(n):
            j = (i+1) % n
            faces.extend(((lo+i, lo+j, hi+j), (lo+i, hi+j, hi+i)))
    # Center fans also triangulate the long straight edges without collinear ears.
    last = (len(levels)-1)*n
    for ring, z, top in [(0,levels[0][0],False),(last,levels[-1][0],True)]:
        c = len(verts); verts.append((0,0,z))
        for i in range(n):
            j = (i+1) % n
            faces.append((c,ring+i,ring+j) if top else (c,ring+j,ring+i))
    solid = M(md.Mesh(np.array(verts,np.float32), np.array(faces,np.uint32)))
    assert solid.status()==md.Error.NoError and solid.volume()>0
    return solid

def cover(g):
    # The small base chamfer clears first-layer flare. The top remains flat between rounded shoulders.
    r = CAP_WIDTH/2
    radius = 1.12
    levels = [(0,r-.16),(.18,r),(CAP_HEIGHT-radius,r)]
    for a in np.linspace(0, math.pi/2, 19)[1:]:
        levels.append((CAP_HEIGHT-radius+radius*math.sin(a),r-radius+radius*math.cos(a)))
    foot = stadium(HALF_SPINE,levels)
    return foot - g['cyl'](0,0,-.1,SCREW_RELIEF+.1,2.04)

def local_features(g,seat):
    r = CAP_WIDTH/2 + CLEARANCE
    # The shallow rolled lip gives the pocket a wall without moving the threaded screw datum.
    # The lower skirt joins the old outer skin above the roof's inner face.
    rim = stadium(HALF_SPINE, [(-.83,3.45),(-.20,3.44),(.023,3.425),(.12,3.405),
                                (.28,3.37),(.47,3.34),(.54,3.30),(RIM_HEIGHT,3.24)])
    rim -= g['cyl'](0,0,-1,2,1.89)
    pocket = stadium(HALF_SPINE,[(0,r),(RIM_HEIGHT-.10,r),(RIM_HEIGHT,r+.09),(5.,r+.09)])
    # Two recessed adhesive lands, leaving solid stop surfaces and a dry central screw well.
    for x in (-8.7,8.7):
        pocket += stadium(2.35,[(-.16,1.35),(0.02,1.35)]).translate((x,0,0))
    return rim.translate((0,0,seat)),pocket.translate((0,0,seat))

def solid_volume(shape):
    return abs(shape.volume())

def file_hash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write_shell(solid,path):
    """Export float32 STL and split any tiny T-junction caused by rounding a nearly flat edge."""
    mesh=solid.to_mesh()
    t=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True)
    t.merge_vertices(digits_vertex=5)
    t.update_faces(t.nondegenerate_faces(height=1e-10));t.update_faces(t.unique_faces())
    t.remove_unreferenced_vertices()
    while not t.is_watertight:
        edges,counts=np.unique(t.edges_sorted,axis=0,return_counts=True)
        broken=edges[counts!=2]
        lengths=np.linalg.norm(t.vertices[broken[:,0]]-t.vertices[broken[:,1]],axis=1)
        assert (counts<=2).all() and max(lengths)<.005,(path,broken)
        a,b=broken[np.argmax(lengths)]
        connected=lambda v:set(broken[broken[:,0]==v,1])|set(broken[broken[:,1]==v,0])
        mid,=connected(a)&connected(b)
        p,q,middle=t.vertices[[a,b,mid]]
        offset=np.linalg.norm(np.cross(q-p,middle-p))/np.linalg.norm(q-p)
        assert offset<1e-6 and np.dot(middle-p,middle-q)<0
        idx,=np.flatnonzero(np.any(t.faces==a,axis=1)&np.any(t.faces==b,axis=1))
        face=t.faces[idx]
        for j in range(3):
            i,k,last=face[j],face[(j+1)%3],face[(j+2)%3]
            if {i,k}=={a,b}:
                faces=t.faces.copy();faces[idx]=[i,mid,last]
                t.faces=np.vstack([faces,[mid,k,last]])
                break
    assert t.is_volume and len(solid.decompose())==1
    t.export(path)

def make(r7,out):
    g = runpy.run_path(str(r7/'source/geometry-r7.py'))
    dest = out/'mechanical'; dest.mkdir(parents=True, exist_ok=True)
    (out/'validation').mkdir(exist_ok=True)
    cap_path = dest/'LAB-40-universal-pill-foot-r8.stl'
    g['write'](cover(g),cap_path)
    foot = g['load'](cap_path)
    print('Capsule foot',foot.bounding_box(),flush=True)
    report = {'units':'mm','foot_size':[CAP_LENGTH,CAP_WIDTH,CAP_HEIGHT],
              'lateral_clearance_per_side':CLEARANCE,'dry_screw_relief':SCREW_RELIEF,
              'adhesive_well_depth':.16,'screw_centers_y':MOUNT_Y,'variants':{}}
    for size,seat in SEAT.items():
        add,cut = local_features(g,seat)
        for style in ('hills','dunes'):
            src = r7/'mechanical'/f'{size}-{style}-shell-r7.stl'
            original = g['load'](src)
            model = original
            for y in MOUNT_Y:
                model = (model + add.translate((0,y,0))) - cut.translate((0,y,0))
            path = dest/f'LAB-40-{size}-{style}-shell-r8.stl'
            write_shell(model,path)
            shell = g['load'](path)
            assert len(shell.decompose())==1
            info = {'input_sha256':file_hash(src),'shell_sha256':file_hash(path),
                    'depth_with_feet':round(seat+CAP_HEIGHT-.05,3),
                    'crown_to_desk_nominal':round(seat+CAP_HEIGHT-shell.bounding_box()[5],3)}
            # Isolate the full delta. R7 wipe face, seal, internal load paths and surrounding texture
            # must survive unchanged outside the small end pockets.
            regions = M.batch_boolean([stadium(HALF_SPINE,[(-.85,3.46),(2,3.46)]).translate((0,y,seat))
                                        for y in MOUNT_Y],md.OpType.Add)
            change = (shell-original)+(original-shell)
            info['delta_outside_pockets_mm3'] = round(solid_volume(change-regions),6)
            assert info['delta_outside_pockets_mm3']<.002,info
            thru, clearance, insert_hits, floors, margins, screw_delta = [], [], [], [], [], []
            for y in MOUNT_Y:
                fitted = foot.translate((0,y,seat))
                insert_hits.append(max(solid_volume(shell ^ fitted.translate((0,0,z))) for z in (0,.12,.3,.55,1,3)))
                # R7 nominal 90-degree M1.6 head / 3.00 mm diameter.
                head = g['cyl'](0,y,seat-.70,.70,.80,1.50)
                screw_zone = g['cyl'](0,y,seat-.90,1.4,1.52)
                screw_delta.append(solid_volume(change^screw_zone))
                assert solid_volume(head^shell) < .002 and solid_volume(head^fitted)<.002
                clearance.append(g['zhits'](fitted,0,y)[0]-seat)
                thru.append(not g['zhits'](shell,0,y))
                for x,dy in [(-10,0),(-8.7,0),(8.7,0),(10,0),(4,1.8),(-4,-1.8)]:
                    hits=g['zhits'](shell,x,y+dy); floors.append(hits[-1]-hits[-2])
                for x,dy in [(5,0),(-5,0),(2,0),(-2,0)]:
                    assert abs(g['zhits'](shell,x,y+dy)[-1]-seat)<.001
                # Check pocket-to-short-edge material at the board-facing projection.
                margins.append(49-abs(y)-(CAP_WIDTH/2+CLEARANCE+.09))
            info.update(pocket_floor_min_sampled_wall=round(min(floors),3),
                        pocket_mouth_to_original_short_edge_in_plan=round(min(margins),3),
                        minimum_top_rim_width=.47,
                        screw_head_cover_clearance=round(min(clearance),3),
                        max_insert_or_extraction_overlap_mm3=round(max(insert_hits),6),
                        screw_seat_change_mm3=round(max(screw_delta),6),
                        through_screw_bores=thru)
            assert all(thru) and min(clearance)>.31 and max(insert_hits)<.002
            assert max(screw_delta)<.002 and min(floors)>.80 and info['crown_to_desk_nominal']>.50
            print(size,style,info,flush=True)
            report['variants'][f'{size}-{style}']=info
    (out/'validation/pill-fit-r8.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('r7',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();make(args.r7.resolve(),args.output.resolve())
