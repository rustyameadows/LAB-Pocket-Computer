"""Create a millimeter 3MF build with three independently replaceable fit-test models."""
from pathlib import Path
import struct,zipfile,sys
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',ns)
def node(parent,tag,**attributes):
    return ET.SubElement(parent,'{'+ns+'}'+tag,attributes)
def mm(v):
    return f'{v:.5f}'.rstrip('0').rstrip('.') or '0'
model=ET.Element('{'+ns+'}model',unit='millimeter')
resources=node(model,'resources')
build=node(model,'build')
for idx,(part,name,x,y) in enumerate([('tray','01 Flat tray',53,128),('lid','02 Rounded lid',130,128),('dummy','03 Inert Jauch gauge',205,128)],1):
    b=(root/'mechanical'/f'jauch-{part}-v4.stl').read_bytes()
    count=struct.unpack_from('<I',b,80)[0]
    coords={};triangles=[]
    for j in range(count):
        v=struct.unpack_from('<9f',b,96+50*j)
        face=[]
        for n in range(0,9,3):
            vx,vy,vz=v[n:n+3]
            xyz=(vx,-vy,-vz) if part=='lid' else (vx,vy,vz)
            face.append(coords.setdefault(xyz,len(coords)))
        triangles.append(face)
    z0=min(v[2] for v in coords)
    shell=node(resources,'object',id=str(idx),name=name,type='model')
    mesh=node(shell,'mesh')
    verts=node(mesh,'vertices')
    for vx,vy,vz in coords:
        node(verts,'vertex',x=mm(vx),y=mm(vy),z=mm(vz-z0))
    tris=node(mesh,'triangles')
    for a,b,c in triangles:
        node(tris,'triangle',v1=str(a),v2=str(b),v3=str(c))
    node(build,'item',objectid=str(idx),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
with zipfile.ZipFile(sys.argv[1],'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>')
    z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
