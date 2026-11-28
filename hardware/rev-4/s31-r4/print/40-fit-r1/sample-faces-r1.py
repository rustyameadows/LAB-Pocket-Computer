"""Sample the physical exterior of the assembled four-inch R4 scene in millimetres.

blender -b LAB-Pocket-S31-40-r4.blend -P sample-faces-r1.py -- scratch-folder
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

folder = Path(sys.argv[sys.argv.index("--") + 1])
folder.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
root = bpy.data.objects["LAB Pocket assembly"]
height = scene["board_height_mm"]
assert abs(height - 163.765) < 1e-5 and abs(scene["panel_top_z_mm"] - 6.21) < 0.001
assert not bpy.data.collections["03 · Removable display and its flex"].hide_render
graph = bpy.context.evaluated_depsgraph_get()
vertices, triangles = [], []
for obj in root.children_recursive:
    if obj.type not in {"MESH", "CURVE"} or obj.hide_render:
        continue
    # Board outline, board ink and screen image are represented separately in PLA.
    if obj.name.startswith(("LAB-Pocket-S31", "LCD active image", "BT1 · Jauch drawing artwork")):
        continue
    part = obj.evaluated_get(graph)
    mesh = part.to_mesh()
    mesh.calc_loop_triangles()
    start = len(vertices)
    vertices.extend(part.matrix_world @ vertex.co for vertex in mesh.vertices)
    triangles.extend(tuple(start + j for j in face.vertices) for face in mesh.loop_triangles)
    part.to_mesh_clear()

tree = BVHTree.FromPolygons(vertices, triangles, all_triangles=True)
width = 80.0
x_values = np.linspace(-width/2, width/2, 801)
y_values = np.linspace(-height/2, height/2, 1639)
for name, sign in (("front", 1), ("rear", -1)):
    heights = np.full((len(y_values), len(x_values)), 0.80, dtype=np.float32)
    for row, y in enumerate(y_values):
        for column, x in enumerate(x_values):
            hit, _, _, _ = tree.ray_cast((x, y, 20*sign), (0, 0, -sign), 40)
            if hit is not None:
                heights[row, column] = max(0.8, sign * (hit.z - 0.8))
    np.save(folder / f"{name}.npy", heights)
    print(name, "height above centre seam in millimetres", heights.max(), flush=True)
