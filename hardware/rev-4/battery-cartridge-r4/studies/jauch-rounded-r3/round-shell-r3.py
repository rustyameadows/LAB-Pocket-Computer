"""Sculpt the matched Jauch shells in their original mounting coordinates (mm)."""
import json
import runpy
import sys
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh

pack, output = map(Path, sys.argv[1:])
r2 = runpy.run_path(str(pack / 'studies/jauch-edge-wrap-r2/edge-relief-r2.py'))
prior = r2['recipe'](pack / 'studies/jauch-landscape-lids-r1')
ease = r2['ease']

def radius_change(qx, qy, target, original):
    """Distance between two tangent rounds, measured on a ray from the new arc centre."""
    length = np.maximum(np.hypot(qx, qy), 1e-10)
    ux, uy = qx / length, qy / length
    ray_to_side = target / np.maximum(np.maximum(ux, uy), 1e-9)
    offset = target - original
    ray_to_arc = offset * (ux + uy) + np.sqrt(np.maximum(0, original**2 - (offset*(ux-uy))**2))
    ray_to_old = np.where(ray_to_side * np.minimum(ux,uy) <= offset, ray_to_side, ray_to_arc)
    move = np.maximum(0, ray_to_old-target) * ease((length/ray_to_old - .21)/.79)
    return move, ux, uy

def sculpt(points, part):
    p = r2['deform'](points, 'matched', prior, part)
    x, y, z = points.T
    d, old_nx, old_ny = r2['boundary'](x,y)
    wave = r2['lobes'](x+d*old_nx, y+d*old_ny)
    # The protected cell extends closer to the camera end of the tray.
    radius = np.where(y>0, 9.8, 12.7) + 3.8*ease((z-10.4)/3) + 1.0*ease((2.45-z)/2.4)
    qx = np.maximum(0, np.abs(x) - (31.7-radius))
    qy = np.maximum(0, np.abs(y) - (49-radius))
    inset, ux, uy = radius_change(qx,qy,radius,3.6)
    corner = (qx>0) & (qy>0)
    nx = np.where(corner, ux*np.sign(x), old_nx)
    ny = np.where(corner, uy*np.sign(y), old_ny)
    near_tower = np.minimum(np.hypot(x+21,y-44.4),np.hypot(x-22,y+44.4))
    keep_hardware = 1 - (1-ease((near_tower-4.2)/5.7))*(1-ease((z-10.35)/2.05))
    inset *= keep_hardware * corner
    relief = np.hypot(p[:,0]-x, p[:,1]-y)
    p[:,0] += relief*(nx-old_nx)*keep_hardware - inset*nx
    p[:,1] += relief*(ny-old_ny)*keep_hardware - inset*ny
    # Ease the board-side wall underneath the pack. Away from the perimeter
    # the complete flat bearing surface, terminal window and bosses are original.
    if part == 'tray':
        roll_x = 2.7 + .90*wave
        roll_z = 1.50 + .68*wave
        a = np.maximum(1-d/roll_x,0)
        b = np.maximum(1-(z-.05)/roll_z,0)
        f = 1 - np.maximum(a,b)/np.maximum(np.hypot(a,b),1e-10)
        protected = r2['mount_guard'](x,y,2.52,1.65)*keep_hardware
        dr = roll_x*a*f*protected
        p[:,0] -= nx*dr
        p[:,1] -= ny*dr
        p[:,2] += roll_z*b*f*protected
    if part == 'lid':
        shoulder = 4.3 + .75*wave
        a = np.maximum(shoulder-d,0)
        b = np.maximum(shoulder-(r2['TOP']-z),0)
        amount, side, up = radius_change(a,b,shoulder,2.4)
        amount *= ease((z-10.65)/1.40) * (a>0)*(b>0)*r2['mount_guard'](x,y,3.0,2.4)*r2['camera_fade'](x,y)
        p[:,0] -= nx*amount*side
        p[:,1] -= ny*amount*side
        p[:,2] -= amount*up
    return p

def form(points, part):
    result = sculpt(points, part)
    if part != 'lid':
        return result
    x,y,z = points.T
    weight = ease((np.abs(x)-16)/7) * ease((np.abs(y)-31)/8) * ease((z-10.75)/2.30)
    select = weight > 1e-7
    # Relax the change of direction at each crest. Filtering displacement
    # leaves the donor surface and the protected screw and register depths intact.
    source = points[select]
    if not len(source):
        return result
    filtered = np.zeros_like(source)
    tap = [(-2.8,1),(-1.4,4),(0,6),(1.4,4),(2.8,1)]
    for dx,wx in tap:
        for dy,wy in tap:
            shifted = source + np.array((dx,dy,0))
            filtered += wx*wy*(sculpt(shifted,part)-shifted)
    blend = weight[select,None]
    result[select] += blend*(source+filtered/256-result[select])
    return result

def load(path):
    mesh = trimesh.load_mesh(path,process=True)
    assert mesh.is_watertight and mesh.is_winding_consistent,path
    solid = m.Manifold(m.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
    assert solid.status()==m.Error.NoError and len(solid.decompose())==1,path
    return solid

def save(solid,path):
    mesh = solid.simplify(.00008).to_mesh()
    trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True).export(path)
    return load(path)

def difference(a,b):
    return abs((a-b).volume()) + abs((b-a).volume())

def camera_angle(body):
    low, high = 15.,60.
    for _ in range(18):
        angle = (low+high)/2
        cone = m.Manifold.cylinder(22,1.13,1.13+22*np.tan(np.radians(angle)),192).translate((0,54.765,5.267))
        if (body^cone).volume() > 1e-5:
            high = angle
        else:
            low = angle
    return low

def within(body,x,y,r,z,height):
    window = m.Manifold.cylinder(height,r,r,72).translate((x,y,z))
    return body ^ window

output.mkdir(parents=True,exist_ok=True)
stock = {part:load(pack/'mechanical'/f'jauch-{part}-v4.stl') for part in ('lid','tray','dummy')}
parts = {}
for part in ('lid','tray'):
    path = output/f'LAB-40-Jauch-matched-{part}-r3.stl'
    solid = stock[part].refine_to_length(.26).warp_batch(lambda p:form(p,part))
    parts[part] = save(solid,path)
    print(part, parts[part].num_tri(),flush=True)
lid, tray = parts['lid'], parts['tray']
shell = lid+tray
fit = {}
bounds = shell.bounding_box()
fit['size_xyz_mm'] = [round(bounds[i+3]-bounds[i],3) for i in range(3)]
fit['peak_above_pcb_mm'] = round(bounds[5],3)
fit['bottom_plane_z_mm'] = round(bounds[2],3)
fit['shell_overlap_mm3'] = round(abs((lid^tray).volume()),6)
fit['max_release_overlap_mm3'] = round(max(abs((lid.translate((0,0,z))^tray).volume()) for z in (.05,.15,.35,.7,1.4,2.8,4.5,8,12)),6)
fit['pouch_dummy_overlap_mm3'] = round(abs((stock['dummy']^shell).volume()),6)
fit['camera_half_angle_deg'] = round(camera_angle(shell),3)
fit['stock_camera_reference_deg'] = round(camera_angle(stock['lid']+stock['tray']),3)
fit['screw_bores_and_seats_max_difference_mm3'] = round(max(difference(within(parts[p],x,y,r,-.02,h), within(stock[p],x,y,r,-.02,h)) for p in parts for x,y,r,h in [(0,44.2,2.36,22),(0,-45.4,2.36,22),(-21,44.4,2.74,9),(22,-44.4,2.74,9)]),6)
foot = m.Manifold.cube((45,84,1.3)).translate((-22.5,-42,-.05))
fit['central_bearing_and_terminal_zone_difference_mm3'] = round(difference(foot^tray,foot^stock['tray']),6)
print(fit,flush=True)
assert fit['shell_overlap_mm3'] < .035 and fit['max_release_overlap_mm3'] < .0001
assert fit['pouch_dummy_overlap_mm3'] < .002 and fit['screw_bores_and_seats_max_difference_mm3'] < .015
assert fit['central_bearing_and_terminal_zone_difference_mm3'] < .01
assert fit['camera_half_angle_deg'] >= fit['stock_camera_reference_deg']-.065
(output/'LAB-40-Jauch-matched-fit-r3.json').write_text(json.dumps(fit,indent=2)+'\n')
