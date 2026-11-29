"""Check the finished, assembly-coordinate STL files against the V4 and R5 pack."""
import json
import sys
from pathlib import Path
import manifold3d as m
import numpy as np
import trimesh

pack, out = (Path(a) for a in sys.argv[1:])
previous = pack / 'studies/jauch-edge-r5'


def load(path):
    t = trimesh.load_mesh(path, process=True)
    assert t.is_volume and t.is_winding_consistent, path
    s = m.Manifold(m.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert s.status() == m.Error.NoError and len(s.decompose()) == 1, path
    return s


def z_hit(body, x, y, z0=25, z1=-1):
    return body.ray_cast((x, y, z0), (x, y, z1))[0].position[2]


plate = load(out / 'LAB-40-Jauch-common-bottom-plate-r6.stl')
dummy = load(pack / 'mechanical/jauch-dummy-v4.stl')
report = {}
for style in ('hills', 'dunes'):
    shell = load(out / f'LAB-40-Jauch-{style}-shell-r6.stl')
    lid = load(previous / f'LAB-40-Jauch-{style}-lid-r5.stl')
    tray = load(previous / f'LAB-40-Jauch-{style}-tray-r5.stl')
    removal = [abs((shell.translate((0, 0, dz)) ^ plate).volume())
               for dz in (0, .01, .05, .1, .25, .5, 1., 2., 4., 8., 12., 16.)]
    loaded_lift = [abs((shell.translate((0, 0, dz)) ^ dummy).volume())
                   for dz in (0, .05, .25, 1., 2., 4., 6., 8., 10.)]
    # Walk the entire perimeter, including the corner radii. Measure the bearing
    # rim from below on the shell and from above on the plate.
    contour = tray.slice(1.0).hull().offset(-0.60).to_polygons()[0]
    seats = []
    for a, b in zip(contour, np.roll(contour, -1, axis=0)):
        for fraction in np.linspace(0, 1, int(np.linalg.norm(b - a)) + 2):
            x, y = a + fraction * (b - a)
            seats.extend([z_hit(shell, x, y, -1, 3), z_hit(plate, x, y, 6, 0)])
    crown_error = max(abs(z_hit(shell, x, y) - z_hit(lid, x, y))
                      for x in np.linspace(-29, 29, 31) for y in np.linspace(-44, 44, 47)
                      if not (abs(x) < 2 and abs(y) > 42))
    # Radial probes through the former irregular joint must meet a continuous wall.
    wall_widths = []
    for z in np.arange(6.0, 10.75, .25):
        for y in np.linspace(-43, 43, 61):
            for sign in (-1, 1):
                hits = shell.ray_cast((39*sign, y, z), (25*sign, y, z))
                assert len(hits) >= 2, (style, y, z)
                wall_widths.append(abs(hits[0].position[0] - hits[1].position[0]))
    screw_error = 0.
    for solid, xy, r, sign, face in [
            (shell, ((0, 44.2), (0, -45.4)), 1.50, 1, 13.30),
            (plate, ((-21, 44.4), (22, -44.4)), 1.90, -1, .05)]:
        for cx, cy in xy:
            for angle in np.linspace(0, 2*np.pi, 64, endpoint=False):
                for shift in (.06, -.25):
                    x, y = np.array([cx, cy]) + (r+shift)*np.array([np.cos(angle), np.sin(angle)])
                    measured = z_hit(solid, x, y, face+sign*4, face-sign*2)
                    screw_error = max(screw_error, abs(measured - (face+sign*min(shift, 0))))
    gaps = []
    for y in np.linspace(-38, 38, 77):
        shell_edge = shell.ray_cast((26, y, 2.15), (35, y, 2.15))[0].position[0]
        plate_edge = plate.ray_cast((35, y, 2.15), (26, y, 2.15))[0].position[0]
        gaps.append(shell_edge - plate_edge)
    # Compare the actual contact-window section on the board-facing side.
    contact_box = m.CrossSection.square((22, 10), center=True).translate((0, -39.7))
    a, b = plate.slice(1.) ^ contact_box, tray.slice(1.) ^ contact_box
    contact_difference = (a - b).area() + (b - a).area()
    result = dict(max_seat_error_mm=max(abs(np.array(seats) - 1.65)),
                  seat_height_above_base_mm=1.65-plate.bounding_box()[2],
                  peak_mm=shell.bounding_box()[5], sampled_crown_difference_vs_r5_mm=crown_error,
                  min_sampled_wall_at_former_joint_mm=min(wall_widths),
                  max_static_and_lift_overlap_mm3=max(removal),
                  max_lift_overlap_with_pouch_mm3=max(loaded_lift),
                  pouch_overlap_mm3=abs((shell ^ dummy).volume()) + abs((plate ^ dummy).volume()),
                  max_screw_seating_error_mm=screw_error, register_clearance_min_mm=min(gaps),
                  register_clearance_max_mm=max(gaps), contact_window_difference_mm2=contact_difference)
    print(style, result, flush=True)
    assert result['max_seat_error_mm'] < .003 and result['max_static_and_lift_overlap_mm3'] < .005
    # The sculpt is tessellated on a new blank. Allow 0.05 mm mesh-to-mesh
    # variation on the rounded shoulders, below one third of a 0.16 mm layer.
    assert result['pouch_overlap_mm3'] < .002 and crown_error < .05 and min(wall_widths) > 1.21
    assert max(loaded_lift) < .002
    assert screw_error < .005 and min(gaps) > .24 and max(gaps) < .26 and contact_difference < .005
    report[style] = {key:round(float(n), 6) for key, n in result.items()}
(out / 'LAB-40-Jauch-fit-r6.json').write_text(json.dumps(report, indent=2) + '\n')
