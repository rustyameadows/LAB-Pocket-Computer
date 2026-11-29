"""Build the R6 common plate and both shells from the cartridge V4 design tree.

Usage: python build-r6.py BATTERY_CARTRIDGE_R4 OUTPUT_DIRECTORY
Requires OpenSCAD (or set OPENSCAD), manifold3d, trimesh and NumPy.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import runpy
import subprocess
import sys

import manifold3d as m
import numpy as np
import trimesh

pack, out = (Path(arg).resolve() for arg in sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
study = pack / 'studies'
r2 = runpy.run_path(str(study / 'jauch-edge-wrap-r2/edge-relief-r2.py'))
r1 = r2['recipe'](study / 'jauch-landscape-lids-r1')
r5 = runpy.run_path(str(study / 'jauch-edge-r5/surface-r5.py'))
construction = Path(__file__).with_name('construction-r6.scad').read_text()
stock = (pack / 'source/pack-v4.scad').read_text().split('if(part=="tray")')[0]


def read_solid(path):
    mesh = trimesh.load_mesh(path, process=True)
    assert mesh.is_volume, path
    solid = m.Manifold(m.Mesh(np.asarray(mesh.vertices, np.float32),
                              np.asarray(mesh.faces, np.uint32)))
    assert solid.status() == m.Error.NoError and len(solid.decompose()) == 1, path
    return solid


def export(solid, path):
    model = solid.simplify(0.00008).to_mesh()
    mesh = trimesh.Trimesh(model.vert_properties[:, :3], model.tri_verts, process=True)
    # Weld sub-micron STL roundoff at the concentric bore/countersink cuts.
    mesh.merge_vertices(digits_vertex=4)
    mesh.update_faces(mesh.nondegenerate_faces(height=1e-10))
    mesh.update_faces(mesh.unique_faces())
    mesh.remove_unreferenced_vertices()
    mesh.export(path)
    read_solid(path)


def cylinder(x, y, bottom, top, r0, r1):
    return m.Manifold.cylinder(top - bottom, r0, r1, 96).translate((x, y, bottom))


def sculpt(points, style):
    formed = r5['deform'](points, style, 'lid', r2, r1)
    # The R5 recipe reshaped vertices at the tray seam. Fade its full displacement
    # to zero below the old sculpt, leaving the complete low bearing rim planar.
    gain = r2['ease']((points[:, 2] - 2.0) / 2.2)
    return points + (formed - points) * gain[:, None]


with TemporaryDirectory() as temp:
    directory = Path(temp)
    source = directory / 'blank.scad'
    source.write_text(stock + construction)
    for part in ('plate', 'shell'):
        path = directory / f'{part}.stl'
        subprocess.run([os.getenv('OPENSCAD', 'openscad'), '--export-format', 'binstl',
                        '-o', str(path), '-D', f'part="{part}"', str(source)], check=True)
        blank = read_solid(path)
        if part == 'plate':
            for x, y in ((-21, 44.4), (22, -44.4)):
                blank -= cylinder(x, y, -0.10, 0.85, 2.05, 1.10)
                blank -= cylinder(x, y, 0.849, 4.85, 1.10, 1.10)
            export(blank, out / 'LAB-40-Jauch-common-bottom-plate-r6.stl')
        else:
            refined = blank.refine_to_length(0.30)
            for style in ('hills', 'dunes'):
                body = refined.warp_batch(lambda pts: sculpt(pts, style))
                for x, y in ((0, 44.2), (0, -45.4)):
                    body -= cylinder(x, y, 9.9, 12.8, 0.99, 0.99)
                    body -= cylinder(x, y, 12.79, 13.45, 0.99, 1.65)
                export(body, out / f'LAB-40-Jauch-{style}-shell-r6.stl')
