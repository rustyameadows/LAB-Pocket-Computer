"""Build a neutral, millimetre-based, five-object plate at the specified XY centres."""
import json, sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
import trimesh
from xml.sax.saxutils import quoteattr

pack,work=map(Path,sys.argv[1:])
study=pack/'studies/jauch-edge-r5'
items=[
    ('Simpler R2 lid',study/'LAB-40-Jauch-hills-lid-r5.stl',40.7,193),
    ('Simpler R2 tray',study/'LAB-40-Jauch-hills-tray-r5.stl',40.7,83),
    ('Dunes lid',study/'LAB-40-Jauch-dunes-lid-r5.stl',118.7,193),
    ('Dunes tray',study/'LAB-40-Jauch-dunes-tray-r5.stl',118.7,83),
    ('4 inch sculpted display frame',pack/'print/modular-fit-r1/LAB-40-coral-frame-r5-kit-r1.stl',206,134.5)]
transforms=[]
with ZipFile(work/'layout.3mf','w',ZIP_DEFLATED,compresslevel=3) as z:
    z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>')
    z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with z.open('3D/3dmodel.model','w') as xml:
        def write(s): xml.write(s.encode())
        write('<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>')
        for i,(name,file,x,y) in enumerate(items,1):
            mesh=trimesh.load_mesh(file,process=True)
            assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume>0,file
            lo,hi=mesh.bounds
            delta=[x-(lo[0]+hi[0])/2,y-(lo[1]+hi[1])/2,-lo[2]]
            transforms.append(dict(name=name,file=str(file.relative_to(pack)),offset=delta))
            write(f'<object id="{i}" name={quoteattr(name)} type="model"><mesh><vertices>')
            for chunk in np.array_split(mesh.vertices,32):
                write(''.join('<vertex x="%.8f" y="%.8f" z="%.8f"/>'%tuple(row) for row in chunk))
            write('</vertices><triangles>')
            for chunk in np.array_split(mesh.faces,32):
                write(''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(row) for row in chunk))
            write('</triangles></mesh></object>')
        write('</resources><build>')
        for i,row in enumerate(transforms,1):
            coords=' '.join(f'{n:.8f}' for n in row['offset'])
            write(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {coords}"/>')
        write('</build></model>')
(work/'positions.json').write_text(json.dumps(transforms,indent=2)+'\n')
