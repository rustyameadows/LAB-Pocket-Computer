"""KiCad free-height review model from Harwin S7121-42R drawing, mm converted to VRML units."""
from pathlib import Path
import math
def add_model(folder):
    yz=[(1.34,.05),(-.94,.05),(-1.15,.105),(-1.29,.24),(-1.31,.42),(-1.22,.57),(-.15,1.55),(.02,1.65),(.92,1.65),(1.10,1.60),(1.19,1.47),(1.17,1.31),(1.06,1.21),(.70,1.21)]
    points=[];faces=[]
    for i,(y,z) in enumerate(yz):
        a=yz[max(0,i-1)];b=yz[min(i+1,len(yz)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
        for x,sg in [(-.75,-1),(.75,-1),(.75,1),(-.75,1)]:
            points.append((x/2.54,(y-sg*.05*dy/l)/2.54,(z+sg*.05*dx/l)/2.54))
    for i in range(len(yz)-1):
        for n in range(4):faces.append([4*i+n,4*i+(n+1)%4,4*i+4+(n+1)%4,4*i+4+n,-1])
    faces.extend([[3,2,1,0,-1],[len(points)-4,len(points)-3,len(points)-2,len(points)-1,-1]])
    out=folder/'LAB-Battery.3dshapes';out.mkdir(exist_ok=True)
    (out/'Harwin-S7121-42R-v2.wrl').write_text('#VRML V2.0 utf8\nShape { appearance Appearance { material Material { diffuseColor 0.78 0.50 0.16 specularColor .9 .8 .5 shininess .65 } } geometry IndexedFaceSet { solid FALSE coord Coordinate { point [\n'+',\n'.join(' '.join(f'{v:.6f}' for v in p) for p in points)+'\n] } coordIndex [\n'+',\n'.join(', '.join(map(str,p)) for p in faces)+'] } }\n')
