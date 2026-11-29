"""Measure any return toward the outside of the connector-end shoulder (mm)."""
import json,sys
from pathlib import Path
import trimesh
import manifold3d as m
import numpy as np

previous,current=map(Path,sys.argv[1:])
summary={}
for style in ('hills','dunes'):
    results={}
    for rev,folder in (('r4',previous),('r5',current)):
        t=trimesh.load_mesh(folder/f'LAB-40-Jauch-{style}-lid-{rev}.stl')
        s=m.Manifold(m.Mesh(np.asarray(t.vertices,np.float32),np.asarray(t.faces,np.uint32)))
        largest_return=0.
        for x in np.linspace(-24,24,97):
            samples=[]
            for z in np.linspace(10.52,13.28,139):
                hits=s.ray_cast((x,-58,z),(x,-43,z))
                assert hits,(x,z)
                samples.append(hits[0].position[1])
            ys=np.asarray(samples)
            largest_return=max(largest_return,float(np.max(np.maximum.accumulate(ys)-ys)))
        results[rev]=round(largest_return,4)
    print(style,results,flush=True)
    assert results['r5']<.005 and results['r5']<results['r4']
    summary[style]=results
(current/'LAB-40-Jauch-end-section-check-r5.json').write_text(json.dumps({'max_outward_return_mm':summary,'x_section_count':97,'z_samples_per_section':139,'x_range_mm':[-24,24],'z_range_mm':[10.52,13.28]},indent=2)+'\n')
