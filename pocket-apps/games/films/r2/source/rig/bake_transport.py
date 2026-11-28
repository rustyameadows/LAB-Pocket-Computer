"""Trace the twelve rear optical sources to the tabletop using the published board mesh.

Launch with Blender in background mode after prepare_cad.py has exported the board.
Each tile stores an individual visibility-weighted, cosine-corrected irradiance field.
"""
from pathlib import Path
import argparse
import sys
import struct
import zlib
import math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
TILE=96
HALF=42.
FLOOR=-8.095
parser=argparse.ArgumentParser(); parser.add_argument('cache',type=Path)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
cache=args.cache
triangles=np.fromfile(cache/'board.f32','<f4').reshape(-1,3,3)
optics=np.fromfile(cache/'rear-centers.f32','<f4').reshape(12,3)
triangles=triangles[triangles[:,:,2].min(axis=1)<-1.701]
mins=triangles.min(axis=1); maxs=triangles.max(axis=1)
atlas=np.zeros((TILE*4,TILE*3),dtype=np.uint8)
# Five samples over the 3.33-mm diffuser: center plus four square-quadrature abscissas.
aperture=((0,0),(-.83,-.83),(.83,-.83),(-.83,.83),(.83,.83))
for index,(cx,cy,cz) in enumerate(optics.tolist()):
    mask=((mins[:,0]<cx+HALF)&(maxs[:,0]>cx-HALF)&(mins[:,1]<cy+HALF)&(maxs[:,1]>cy-HALF))
    points=triangles[mask].reshape(-1,3)
    faces=np.arange(len(points)).reshape(-1,3)
    mesh=BVHTree.FromPolygons(points.tolist(),faces.tolist(),all_triangles=True)
    origins=[Vector((cx+sx,cy+sy,cz-.425)) for sx,sy in aperture]
    tile=np.zeros((TILE,TILE),dtype=np.uint8)
    for y in range(TILE):
        py=cy+((y+.5)/TILE*2-1)*HALF
        for x in range(TILE):
            px=cx+((x+.5)/TILE*2-1)*HALF
            target=Vector((px,py,FLOOR+.012))
            irradiance=0.
            for org in origins:
                ray=target-org; distance=ray.length; direction=ray/distance
                hit=mesh.ray_cast(org,direction,distance)
                if hit[0] is None:
                    # One cosine from emitter, one from matte table; normalize to its central value.
                    h=org.z-target.z
                    irradiance+=(h*h/(distance*distance))**2
            tile[y,x]=round(math.sqrt(irradiance/len(origins))*255)
    top=index//3*TILE;left=index%3*TILE
    atlas[top:top+TILE,left:left+TILE]=tile
    print('TRANSFER', index+1, 'peak',tile.max(),'mean',tile.mean(),flush=True)
def png_chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
w,h=atlas.shape[1],atlas.shape[0]
raw=b''.join(b'\x00'+row.tobytes() for row in atlas)
out=b'\x89PNG\r\n\x1a\n'+png_chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+png_chunk(b'IDAT',zlib.compress(raw,9))+png_chunk(b'IEND',b'')
(cache/'floor-transfer.png').write_bytes(out)
