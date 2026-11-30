"""Blender. Render the actual R4 GLB using the same studio and missing-body envelopes as R3."""
import sys
from pathlib import Path
work,repo=[Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:]]
baseline=repo/"hardware/rev-4/main-40-m2-r3/source/camera-post-review-r1/render-r1.py"
scene=baseline.read_text().split("anchor={}")[0]
scene=scene.replace("host-r3.glb","host-r4.glb").replace("LAB-40-M2-r3","LAB-40-solid-posts-r4")
exec(compile(scene,str(baseline),"exec"))
views=[("front-full",1,101,110.12,178,640,980),("rear-full",-1,101,110.12,178,640,980),
       ("front-keys",1,101,168.4,38,720,420),("rear-camera",-1,101,75.5,38,720,420)]
markers={}
for name,side,x,y,scale,width,height in views:
    s.render.resolution_x,s.render.resolution_y=width,height
    direction=Vector((.05*side,-.10 if "full" in name else -.24,side)).normalized()
    right=Vector((0,1,0)).cross(direction).normalized()
    up=direction.cross(right).normalized()
    aim=pos(x,y,.75)
    cam.location=aim+direction*230
    cam.rotation_euler=Matrix((right,up,direction)).transposed().to_quaternion().to_euler()
    data.ortho_scale=scale
    bpy.context.view_layer.update()
    markers[name]={ref:project(pos(*parts[ref]["xy"],4.1 if side==1 else -2.5))
                   for ref in ("H41","H42","H43","H901","H902")}
    s.render.filepath=str(work/(name+".png"))
    bpy.ops.render.render(write_still=True)
(work/"markers.json").write_text(json.dumps(markers))
