"""Use V3's existing populated studio. Both command-line directories are scratch data."""
from pathlib import Path
import sys, ast
here=Path(__file__).resolve().parent
fit, sections=map(lambda s:Path(s).resolve(),sys.argv[-2:])
# Execute the original versioned scene setup up to its first photograph, skipping its outputs.
scene_script=here/'render-v3.py'
parsed=ast.parse(scene_script.read_text(),filename=str(scene_script))
prefix=[]
for stmt in parsed.body:
    if isinstance(stmt,ast.Assign) and ast.unparse(stmt.targets[0])=='free.hide_render':break
    prefix.append(stmt)
assert ast.unparse(prefix[-1]).startswith('def photo')
g={'__file__':str(scene_script)}
args=sys.argv[:]
try:
    sys.argv=[*sys.argv,str(fit)]
    exec(compile(ast.Module(body=prefix,type_ignores=[]),str(scene_script),'exec'),g)
finally:sys.argv=args
from mathutils import Vector
import bpy
s=g['s']; cam=g['co']; stl=g['stl']; mat=g['mat']
free,body,device=g['free'],g['body'],g['device']
free.hide_render=True
for o in g['cord']:o.hide_render=True
for o in [body,g['seated'],g['strip']]:o.hide_render=True
orange=mat('Rear bearing ink',(1.0,.118,.012),.56)
blue=mat('Bottom edge support ink',(.015,.48,.92),.47)
rear=stl(sections/'rear-mask-pcb.stl',orange)
partial=stl(sections/'partial-rail.stl',g['ivory'])
# Look down at the rear without letting the battery obscure the mating strip.
def shot(name,pt,direction,scale,w,h):
    v=Vector(direction).normalized()
    cam.location=Vector(pt)+v*300
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale;s.render.resolution_x=w;s.render.resolution_y=h
    s.cycles.samples=32;s.render.filepath=str(sections/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
shot('seated-reveal',(0,1,22.5),(-.14,1.8,.44),91,1400,620)
partial.hide_render=True
# A straight-on view of the actual populated rear with the contact impression on the PCB.
for o in s.objects:
    if o.name in ['Recessed port shield','Port opening','Receptacle tongue']:o.hide_render=True
shot('board-imprint',(0,-1,24),(0,1,.045),88,1400,590)
for o in device:o.hide_render=True
rear.hide_render=True
op=stl(sections/'open-front.stl',g['ivory'])
rm=stl(sections/'rear-mask-plastic.stl',orange)
bm=stl(sections/'bottom-mask-plastic.stl',blue)
shot('receiver',(0,-2,17.4),(.12,-1.22,.92),94,1400,610)
