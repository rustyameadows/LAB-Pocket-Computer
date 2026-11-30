"""Check the installed R12 meshes against visible components of the rear host scene."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

rev4,out=(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:])
scene=bpy.context.scene
origin=bpy.data.objects['jauch lid'].location.copy()
bpy.context.view_layer.update()
source=rev4/'battery-cartridge-r4/studies/jauch-lower-seam-r6/source/check-board-r6.py'
# Reuse the R6 evaluated-mesh, ray containment, and interference functions.
defs=source.read_text()
tools={'bpy':bpy,'Vector':Vector,'BVHTree':BVHTree,'origin':origin}
exec(compile(defs[defs.index('def collider('):defs.index('objects={}')],str(source),'exec'),tools)
excluded=('BT1 ·','jauch tray','jauch lid','Closure shank','Mount shank','Flush upper screw head',
          'Underside screw head','Captive M2','Terminal PCB','Upper termination','Insulated factory',
          'Semitec JT sensor','Insulated sensor tail','LAB  /','4820 mAh','V+ gold','TS gold','GND gold',
          'RATE gold','Studio floor','Harwin free')
objects={o.name:tools['collider'](o) for o in scene.objects if o.type in ('MESH','CURVE')
         and not o.hide_render and not any(c.hide_render for c in o.users_collection)
         and not o.name.startswith(excluded)}
objects={name:o for name,o in objects.items() if o is not None}
report={'reference_scene':'R4 populated cartridge host (same scene as the mounted render)',
        'visible_host_meshes':len(objects),'sizes':{}}
for size in ('standard','slim'):
    shell=tools['load_shell'](out/'mechanical'/f'LAB-40-{size}-triple-reed-shell-r12.stl')
    hits=[n for n,obj in objects.items() if tools['contacts'](shell,obj)]
    report['sizes'][size]={'intersecting_host_objects':hits}
    print(size,hits,flush=True)
(out/'validation/host-fit-r12.json').write_text(json.dumps(report,indent=2)+'\n')
assert not any(r['intersecting_host_objects'] for r in report['sizes'].values()),report
