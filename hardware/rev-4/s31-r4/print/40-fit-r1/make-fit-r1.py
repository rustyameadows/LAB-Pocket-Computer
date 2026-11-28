"""Build the 4-inch R4 fit model and flat print plate from sampled CAD surfaces.

python make-fit-r1.py REPOSITORY SCRATCH OUTPUT
Dependencies: numpy and manifold3d. Run sample-faces-r1.py in Blender first.
"""
import argparse
import importlib.util
import json
import re
import struct
from pathlib import Path

import manifold3d as manifold
import numpy as np


def load_tools(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parser = argparse.ArgumentParser(description=__doc__)
for argument in ("repository", "scratch", "output"):
    parser.add_argument(argument, type=Path)
args = parser.parse_args()
hardware = args.repository / "hardware"
study = hardware / "rev-4/s31-r4"
base = load_tools("lab_print", hardware / "rev-a/print/make_model.py")
prior = load_tools("lab_surface", hardware / "rev-2/print/make-print-v9b.py")
panel = json.loads((study / "source/panel-envelopes-r4.json").read_text())["40"]
width, length = panel["board_width"], panel["board_height"]
pcb_text = (study / "40/LAB-Pocket-S31-40-r4.kicad_pcb").read_text()
outline = base.pad(width/2, length/2, width, length, 2, -.1, 12)
pins = [(23, 92), (56, 87)]  # Blind sockets occupy the thick overlap of panel and battery.


def relief(name):
    heights = np.load(args.scratch / f"{name}.npy").round(3)
    assert heights.shape == (1639, 801)
    assert np.isclose(heights.max(), {"front": 5.41, "rear": 8.856}[name], atol=.003)
    for x, y in pins:
        row = round(y / length * (len(heights) - 1))
        column = round(x * 10)
        assert heights[row-21:row+22, column-21:column+22].min() > 3.5
    solid = prior.height_solid(heights)
    return solid.scale((1, length / ((heights.shape[0]-1)*.1), 1)) ^ outline


def key_numbers():
    segments = dict(a=(0,.78,1.02,.40), b=(.34,.40,.40,.83),
                    c=(.34,-.40,.40,.83), d=(0,-.78,1.02,.40),
                    e=(-.34,-.40,.40,.83), f=(-.34,.40,.40,.83), g=(0,0,1.02,.40))
    digits = ("abcdef","bc","abdeg","abcdg","bcfg","acdfg","acdefg","abc","abcdefg","abcdfg")
    marks = []
    labels = re.findall(r'\(gr_text "(\d{2})"\s+\(at ([\d.]+) ([\d.]+) 0\)\s+\(layer "F.SilkS"\)', pcb_text)
    assert sorted(label for label, _, _ in labels) == [f"{i:02}" for i in range(1, 21)]
    for label, board_x, board_y in labels:
        x, y = float(board_x)-61, 192-float(board_y)
        for char, offset in zip(label, (-.68, .68)):
            for segment in digits[int(char)]:
                dx, dy, w, h = segments[segment]
                marks.append(base.pad(x+dx+offset, y+dy, w, h, .07, .77, 1.18))
    return base.union(marks)


def add_sockets(half):
    cuts = []
    for x, y in pins:
        cuts += [base.cylinder(x, y, -.1, 2.85, 1.72), base.cylinder(x, y, -.01, .35, 1.99, 1.71)]
    return half - base.union(cuts)


def save_stl(solid, path):
    vertices, faces = prior.printable_arrays(solid)
    triangles = vertices[faces].astype(np.float64)
    normals = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    records = np.zeros(len(faces), dtype=[("normal","<f4",3),("verts","<f4",(3,3)),("attr","<u2")])
    records["normal"], records["verts"] = normals, triangles
    with path.open("xb") as stream:
        stream.write(b"LAB Pocket S31 R4 | four-inch fit model | millimetres".ljust(80,b" "))
        stream.write(struct.pack("<I", len(faces)))
        stream.write(records.tobytes())


front, rear = relief("front"), relief("rear")
# The active-area boundary is the one detail added to the otherwise flat glass.
active = panel["active"]
x = (width-panel["width"])/2 + panel["active_left"] + active/2
y = length - panel["screen_pad"] - panel["active_top"] - active/2
square = base.rounded(x, y, active, active, .35)
border = (square - square.offset(-.55)).extrude(.54).translate((0, 0, 5.07))
front = (front - border) + key_numbers()

# Bridgeable, shallow recesses mark where plugs and cards enter the sampled bodies.
usb = base.pad(40, .58, 7.3, 2.4, .28, 1.59, 3.39)
jack = base.cylinder(0, 0, 0, 3.05, 1.55).rotate((0,90,0)).translate((.05, 192-85.3, 3.26))
sd_slots = [base.pad(x, 1.75, 10.65, 2.35, .22, 1.10, 1.85) for x in (18,62)]
rear = rear - base.union([usb, jack, *sd_slots])
front, rear = front.set_tolerance(.005), rear.set_tolerance(.005)
assembly = (front + rear.mirror((0,0,1))).translate((0,0,8.856))
front_half = add_sockets(front)
rear_half = add_sockets(rear).mirror((1,0,0)).translate((width,0,0))
pin = base.pin()
for body in (front_half, rear_half, pin, assembly):
    assert body.status() == manifold.Error.NoError and len(body.decompose()) == 1
assert np.allclose(assembly.bounding_box(), (0,0,0,width,length,14.266), atol=.005)
plate = [("Front - 4 inch LCD and twenty keys", front_half, 37, 49),
         ("Rear - bonded pack, GPS and camera", rear_half, 138, 49),
         ("Alignment pin A", pin, 121, 38), ("Alignment pin B", pin, 134, 38)]
args.output.mkdir(parents=True, exist_ok=True)
save_stl(assembly, args.output / "LAB-Pocket-S31-40-R4-assembled-mm-print-r1.stl")
base.arrays = prior.printable_arrays
base.plate_3mf(plate, args.scratch / "base-plate.3mf")
print("Assembled model in millimetres", assembly.bounding_box(), "triangles", assembly.num_tri())
