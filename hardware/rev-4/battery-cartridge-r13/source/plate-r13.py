"""Make a short-edge-down standard Dunes plate from a neutral two-mesh Bambu project."""
import io,json,math,re,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image,ImageOps

work=Path(sys.argv[1])
def meta(obj,key,value):
    e=obj.find(f"metadata[@key='{key}']")
    if e is None:e=ET.SubElement(obj,'metadata',key=key)
    e.set('value',str(value))
def png(size):
    im=Image.open(work/'images/plate.png').convert('RGB')
    canvas=Image.new('RGB',(size,size),im.getpixel((0,0)));im=ImageOps.contain(im,(size,size),Image.Resampling.LANCZOS)
    canvas.paste(im,((size-im.width)//2,(size-im.height)//2));buf=io.BytesIO();canvas.save(buf,'PNG');return buf.getvalue()
# Reuse the R3 manual tree contact strategy on the two short rims and concealed
# roof. Subdivide large faces to avoid accidentally painting a whole end wall.
patches=[(-26,-21,-50,-43),(-11,-7,-50,-43),(7,10,-50,-43),(22,26,-50,-43),
         (17,22,44,50),(-27,-23,44,50),(-17,-12,-20,-15),(12,17,-20,-15)]
def paint(t,rects,depth=0):
    lo=t.min(axis=0);hi=t.max(axis=0);touch=[]
    for left,right,near,far in rects:
        if hi[0]<left or lo[0]>right or hi[1]<near or lo[1]>far:continue
        if left<=lo[0]<=hi[0]<=right and near<=lo[1]<=hi[1]<=far:return b'4'
        touch.append((left,right,near,far))
    if not touch:return b'0'
    if depth==5:
        x,y=t.mean(0);return b'4' if any(l<=x<=r and n<=y<=f for l,r,n,f in touch) else b'0'
    a,b,c=t;ab,bc,ca=(a+b)*.5,(b+c)*.5,(c+a)*.5
    children=[paint(np.array(v),touch,depth+1) for v in ((a,ab,ca),(ab,b,bc),(bc,c,ca),(ab,bc,ca))]
    if len(children[0])==1 and len(set(children))==1:return children[0]
    return b''.join(children)+b'3'
with ZipFile(work/'native/BottomUp.3mf') as src:
    key='Metadata/model_settings.config';root=ET.fromstring(src.read(key))
    board=src.read('3D/3dmodel.model')
    plate=root.find('plate');meta(plate,'plater_name','Dunes R13 | Adafruit base and hollow shell')
    for inst in list(plate.findall('model_instance')):plate.remove(inst)
    objects=root.findall('object');assert len(objects)==2
    for obj in objects:
        name=obj.find("metadata[@key='name']").get('value')
        is_lid=name.startswith('Dunes');oid=obj.get('id')
        meta(obj,'enable_support',int(is_lid))
        if is_lid:
            meta(obj,'support_type','tree(manual)');meta(obj,'support_style','tree_slim');meta(obj,'support_on_build_plate_only',0)
            lid_id=oid
        inst=ET.SubElement(plate,'model_instance')
        for k,v in (('object_id',oid),('instance_id',0),('identify_id',int(oid)*2+4)):meta(inst,k,v)
    meta(plate,'thumbnail_file','Metadata/plate_1.png');meta(plate,'thumbnail_small_file','Metadata/plate_1_small.png')
    assembly=ET.fromstring(board)
    ref=next(x for x in assembly.findall('.//{*}resources/{*}object') if x.get('id')==lid_id)
    part_path=next(v.lstrip('/') for k,v in ref.find('.//{*}component').attrib.items() if k.endswith('}path'))
    raw=src.read(part_path);part=ET.fromstring(raw)
    v=np.array([[float(t.get(k)) for k in 'xyz'] for t in part.iterfind('.//{*}vertex')])
    faces=np.array([[int(t.get(k)) for k in ('v1','v2','v3')] for t in part.iterfind('.//{*}triangle')])
    a=math.radians(65);c,s=math.cos(a),math.sin(a)
    rotation=np.array([[1,0,0],[0,c,s],[0,-s,c]])
    tr=np.array([172,132,-(v@rotation)[:,2].min()])
    transform=' '.join(f'{n:.10g}' for n in [*rotation.ravel(),*tr])
    board,n=re.subn(rb'(<item\s+objectid="'+lid_id.encode()+rb'"[^>]*? transform=")[^"]*',lambda hit:hit[1]+transform.encode(),board);assert n==1
    tri=v[faces];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-12)
    candidate=((norm@rotation)[:,2]<-.38)&(norm[:,2]<.15)
    lo,hi=tri.min(axis=1),tri.max(axis=1)
    ranges=np.zeros(len(faces),bool)
    for l,r,n,f in patches:ranges|=(hi[:,0]>=l)&(lo[:,0]<=r)&(hi[:,1]>=n)&(lo[:,1]<=f)
    marks={}
    for idx in np.flatnonzero(candidate&ranges):
        mark=paint(tri[idx,:,:2],patches)
        if mark!=b'0':marks[idx]=mark
    # Protect both visible pill pockets and both end screws from support contact.
    center=tri.mean(axis=1)
    for x,y in ((0,44.2),(0,-45.4),(-17,48.3),(17,-48.3)):
        for idx in np.flatnonzero((abs(center[:,0]-x)<4.5)&(abs(center[:,1]-y)<3.8)):
            if idx not in marks:marks[idx]=b'8'
    count=iter(range(len(faces)))
    def stamp(match):
        idx=next(count)
        return match[0][:-2]+b' paint_supports="'+marks[idx]+b'"/>' if idx in marks else match[0]
    stamped=re.sub(rb'<triangle\s[^<>]*/>',stamp,raw)
    assert next(count,None) is None and marks
    changes={part_path:stamped,'3D/3dmodel.model':board,key:ET.tostring(root,encoding='utf-8',xml_declaration=True),
             'Metadata/plate_1.png':png(512),'Metadata/plate_1_small.png':png(128)}
    file=work/'print/LAB-40-Dunes-bottom-up-Adafruit-P1S-r13.3mf'
    with ZipFile(file,'w',ZIP_DEFLATED,compresslevel=5) as dest:
        for key in src.namelist():
            if key not in changes:dest.writestr(key,src.read(key))
        for key,data in changes.items():dest.writestr(key,data)
    print('painted facets',len(marks),'of',len(faces))
