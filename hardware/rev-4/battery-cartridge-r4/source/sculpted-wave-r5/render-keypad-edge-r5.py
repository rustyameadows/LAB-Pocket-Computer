"""Render one loose R5 frame in the R4 coral studio. Pass an output directory after --."""
import sys
from pathlib import Path
import bpy
import bmesh

source = Path(__file__).resolve().parent
studio_script = source.with_name("sculpted-wave-r4") / "coral-turntable-review-r1.py"
output_dir = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
sys.argv = ["blender", "--", str(output_dir), "single"]
studio_scene = {"__file__": str(studio_script)}
setup = studio_script.read_text().split("if mode=='proof':")[0]
exec(compile(setup, str(studio_script), "exec"), studio_scene)

frame = studio_scene["frame"]
bpy.ops.wm.stl_import(filepath=str(source / "cad/LAB-40-sculpted-wave-mounted-r5.stl"))
imported = bpy.context.object
geometry = imported.data
geometry.materials.append(frame.data.materials[0])
frame.data = geometry
bpy.data.objects.remove(imported, do_unlink=True)
mesh = bmesh.new()
mesh.from_mesh(geometry)
for face in mesh.faces:
    face.smooth = True
for edge in mesh.edges:
    if edge.is_manifold:
        edge.smooth = edge.calc_face_angle(0) < .49
mesh.to_mesh(geometry)
mesh.free()

studio_scene["state"]("loose")
studio_scene["s"].cycles.samples = 144
studio_scene["s"].render.image_settings.quality = 97
studio_scene["exposure"](
    "LAB-40-coral-keypad-edge-r5", studio_scene["rim"], studio_scene["around"](0, 33),
    112, (1200, 720), (0, 0, 1),
)
