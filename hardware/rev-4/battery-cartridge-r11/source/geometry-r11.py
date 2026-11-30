"""Build the lengthwise Triple Reed lid from the untextured R6 construction.
Run with a repo hardware/rev-4 directory, output directory, and scratch directory.
Set OPENSCAD to an executable when it is not on PATH.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

import manifold3d as md
import numpy as np

W, L, CORNER = 63.4, 98.0, 3.6
ROLL = 2.4
Y_MOUNTS = (44.2, -45.4)
PITCH = 6.0 / 3  # Reference frame 18, Polaroid side/top rail width / three reeds.
RISE = 1.26
N_RIBS = 31


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def untextured_blank(rev4, scratch):
    pack = rev4 / 'battery-cartridge-r4'
    stock = (pack / 'source/pack-v4.scad').read_text().split('if(part=="tray")')[0]
    construction = (pack / 'studies/jauch-lower-seam-r6/source/construction-r6.scad').read_text()
    path = scratch / 'blank.scad'
    path.write_text(stock + construction)
    stl = scratch / 'blank.stl'
    subprocess.run([os.environ.get('OPENSCAD', 'openscad'), '--export-format', 'binstl',
                    '-D', 'part="shell"', '-o', str(stl), str(path)], check=True)
    return stl


def rib_skin(z_flat):
    # Carry the ellipse over the short-end roll, then ease to zero above the joint.
    # X sampling follows an ellipse so the deep narrow valleys retain their section.
    nodes = -np.cos(np.linspace(0, np.pi, 29)) * PITCH/2
    xs = np.unique(np.concatenate([nodes + PITCH*i for i in range(-15, 16)]))
    # End stations are denser where the shoulders and both pocket runouts curve.
    # Intervening runs are straight and need only two endpoints.
    u_end = np.linspace(0, .21, 101)
    u = np.r_[u_end, .5, 1-u_end[::-1]]
    inset = .45
    corner = CORNER - inset
    dx = np.maximum(np.abs(xs) - (W/2-CORNER), 0)
    y_end = L/2-CORNER + np.sqrt(np.maximum(0, corner**2-dx**2))
    x = np.broadcast_to(xs[:, None], (len(xs), len(u)))
    y = y_end[:, None] * (2*u[None, :] - 1)
    ax, ay = abs(x)-(W/2-CORNER), abs(y)-(L/2-CORNER)
    d = CORNER - np.hypot(np.maximum(ax, 0), np.maximum(ay, 0)) - np.minimum(np.maximum(ax, ay), 0)
    nominal = z_flat - ROLL + np.sqrt(ROLL**2 - np.maximum(ROLL-d, 0)**2)
    local_x = (x + PITCH/2) % PITCH - PITCH/2
    section = np.sqrt(np.maximum(0, 1 - (2*local_x/PITCH)**2))
    taper = smooth((d-.62)/2.0)
    for cy in Y_MOUNTS:
        # Distance to the actual 6 x 3 capsule, including its round ends.
        gap = np.hypot(np.maximum(abs(x)-1.5, 0), y-cy)-1.5
        taper = taper*smooth((gap-.12)/1.05)
    height = RISE * section * taper
    # Bury vanishing tips and valleys slightly inside the faceted blank.
    # This leaves one continuous skin and no visible perimeter lip.
    upper = nominal + height - .034*(1 - height/RISE)
    lower = nominal - .28
    top = np.stack((x,y,upper),axis=-1).reshape(-1,3)
    bottom = np.stack((x,y,lower),axis=-1).reshape(-1,3)
    grid = np.arange(len(top)).reshape(x.shape)
    a,b,c,e = [p.ravel() for p in (grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:])]
    faces = np.vstack((np.stack((a,b,c),axis=-1),np.stack((a,c,e),axis=-1)))
    loop = np.r_[grid[:,0],grid[-1,1:],grid[-2::-1,-1],grid[0,-2:0:-1]]
    nxt = np.roll(loop,-1)
    n = len(top)
    walls = np.vstack((np.stack((loop,loop+n,nxt+n),axis=-1),np.stack((loop,nxt+n,nxt),axis=-1)))
    tris = np.vstack((faces, faces[:,::-1]+n, walls))
    result = md.Manifold(md.Mesh(np.float32(np.vstack((top,bottom))),np.uint32(tris)))
    assert result.status() == md.Error.NoError
    return result.simplify(.0006)


def build(rev4, out, scratch):
    for name in ('mechanical','validation'):
        (out/name).mkdir(exist_ok=True, parents=True)
    scratch.mkdir(exist_ok=True,parents=True)
    g = runpy.run_path(str(rev4/'battery-cartridge-r7/source/geometry-r7.py'))
    r8 = runpy.run_path(str(rev4/'battery-cartridge-r8/source/geometry-r8.py'))
    r7dir = rev4/'battery-cartridge-r7/mechanical'
    r10dir = rev4/'battery-cartridge-r10/mechanical'
    blank = g['load'](untextured_blank(rev4,scratch)).refine_to_length(1.0)
    foot = g['load'](r10dir/'LAB-40-starter-insert-r10.stl')
    tube = g['cyl']
    report = {'frame_reference':'18-triple-polaroid-r3, side/top section',
              'pitch_mm':PITCH, 'centerline_peak_to_valley_mm':RISE,
              'crests':N_RIBS, 'interior_grooves':N_RIBS-1, 'sizes':{}}
    for size, cell_type in [('standard','jauch'),('slim','batteryspace')]:
        z = r8['SEAT'][size]
        shell = g['make_shell'](blank, cell_type).simplify(.001)
        shell = shell + rib_skin(z)
        floor = z-.48
        head = z-1
        cut = r8['stadium'](1.5,[(floor,1.50),(z+3.5,1.50)])
        cut += tube(0,0,2.50,head-.51-2.50+.002,.99)
        cut += tube(0,0,head-.51,.51,.99,1.50) + tube(0,0,head,floor-head+.005,1.50)
        for cy in Y_MOUNTS:
            shell = shell-cut.translate((0,cy,0))
        path = out/'mechanical'/f'LAB-40-{size}-triple-reed-shell-r11.stl'
        r8['write_shell'](shell.simplify(.0003), path)
        shell = g['load'](path)
        assert len(shell.decompose()) == 1
        shell_data = {'shell_file':path.name, 'base_to_highest_rib_mm':round(shell.bounding_box()[5]-.05,3)}
        # Measure every valley and crest on the finished STL, not the analytic field.
        heights = np.array([g['zhits'](shell,xx,0)[-1] for xx in range(-31,32)])
        peaks = np.flatnonzero((heights[1:-1]>heights[:-2]+.02)&(heights[1:-1]>heights[2:]+.02))
        assert len(peaks)==N_RIBS
        assert np.allclose(heights[3:-3:2],z+RISE,atol=.004)
        assert np.allclose(heights[4:-4:2],z,atol=.004)
        shell_data['measured_crests_at_midspan']=len(peaks)
        screw_info = []
        for cy in Y_MOUNTS:
            insert = foot.translate((0,cy,floor+.04))
            head_gauge = tube(0,cy,head-.70,.70,.80,1.50)
            bore = tube(0,cy,2.56,head-.7-2.56,.8)
            access = tube(0,cy,head,z+2-head,1.45)
            assert max(abs((shape^shell).volume()) for shape in (insert,head_gauge,bore,access))<.001
            assert not g['zhits'](shell,0,cy)
            land = (insert.slice(floor+.041) ^ shell.slice(floor-.005)).area()
            rim = g['zhits'](shell,3.05,cy)[-1]
            rise = insert.bounding_box()[5]-rim
            assert land>5 and .59<rise<.61
            screw_info.append(dict(y_mm=cy,adhesive_land_mm2=round(land,2),foot_local_rise_mm=round(rise,3)))
        shell_data['pockets']=screw_info
        shell_data['bases']={}
        for kind in (('jauch','adafruit328') if size=='standard' else ('batteryspace',)):
            base_path = r7dir/f'{kind}-base-r7.stl'
            base=g['load'](base_path)
            cell=g['load'](r7dir/f'{kind}-protected-pack-gauge-r7.stl')
            card=g['load'](r7dir/'terminal-board-envelope-r7.stl')
            w,l,t,cy,bed,_=g['cells'][kind]
            sensor=g['block'](0,cy,4,14,bed+.2+t,.5)
            obs=base+cell+card+sensor
            clearance=min(g['zhits'](shell,xx,cy+dy)[0] for xx in (-1.8,0,1.8) for dy in (-6,0,6))-(bed+.2+t+.5)
            inter=max(abs((obs ^ shell.translate((0,0,dz))).volume()) for dz in (0,.15,.5,1,2,4,8,16))
            assert inter<.006 and clearance>.1, (kind,inter,clearance)
            shell_data['bases'][kind]=dict(existing_base_sha256=hashlib.sha256(base_path.read_bytes()).hexdigest(),
                    max_sampled_install_intersection_mm3=round(inter,7), sensor_clearance_mm=round(clearance,3))
        report['sizes'][size]=shell_data
        print(size, shell_data,flush=True)
    (out/'validation'/'triple-reed-fit-r11.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__ == '__main__':
    build(*(Path(a).resolve() for a in sys.argv[1:]))
