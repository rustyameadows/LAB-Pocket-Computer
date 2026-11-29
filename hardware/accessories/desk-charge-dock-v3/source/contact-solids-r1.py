"""Read the delivered V3 STL. Make review-only cuts, contact masks and 2D section data."""
import json, sys
from pathlib import Path
import numpy as np
import manifold3d as m
import trimesh as tm
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
mesh=tm.load(root/'mechanical/LAB-40-desk-dock-fit-body-v3.stl',force='mesh')
dock=m.Manifold(m.Mesh(np.ascontiguousarray(mesh.vertices,np.float32),np.ascontiguousarray(mesh.faces,np.uint32)))
assert dock.status()==m.Error.NoError
local=dock.translate((0,5,-16)).rotate((12,0,0))
def box(x0,x1,d0,d1,h0,h1):
    return m.Manifold.cube((x1-x0,d1-d0,h1-h0)).translate((x0,d0,h0))
def save(stem,solid):
    solid=solid.rotate((-12,0,0)).translate((0,-5,16))
    a=solid.to_mesh64()
    tm.Trimesh(a.vert_properties[:,:3],a.tri_verts,process=False).export(out/(stem+'.stl'))
def loops(a):return [p.tolist() for p in a.to_polygons()]
def xf(mask,normal):
    # Map an X,H face into the rear-facing normal with its outermost face at normal.
    return mask.extrude(.023).rotate((90,0,0)).translate((0,normal,0))
# Slice just inside the solid to overcome the binary STL's coordinate quantization.
# Use the actual 2 mm board corner radius. Only the bottom 8 mm can intersect the rail.
outline=(m.CrossSection.square((76,159.765),True).offset(2,circular_segments=64)
         .translate((0,163.765/2)))
rear=local.rotate((-90,0,0)).slice(-.801) ^ outline
rear=rear ^ m.CrossSection.square((80,7.76)).translate((-40,.002))
bottom=local.slice(-.002) ^ m.CrossSection.square((80,1.60),True)
assert 75<rear.area()<90 and 7.5<bottom.area()<8.0
# Offset the render pigment 0.04 mm to prevent z-fighting; the masks themselves are exact.
save('rear-mask-pcb',xf(rear,.851))
save('rear-mask-plastic',xf(rear,.786))
save('bottom-mask-plastic',bottom.extrude(.025).translate((0,0,.012)))
save('bottom-mask-pcb',bottom.extrude(.025).translate((0,0,-.046)))
# Remove two thirds of the rear support for a see-inside rendering; preserve the weight seats.
save('partial-rail',local-box(-50,15,.30,17,-.01,16))
# Reverse view of receiving face. Remove front lip, upright strip and near guides in the illustration.
save('open-front',local-box(-50,50,-25,-.805,-.02,20))
sections={}
for name,x in [('edge stop',-31.5),('microSD',-22),('USB-C',0)]:
    # After this rotation cross-section coordinates are (-h, d).
    cs=local.rotate((0,-90,0)).slice(x)
    sections[name]=dict(x=x,loops=[[[float(d),float(-neg_h)] for neg_h,d in p] for p in cs.to_polygons()])
(out/'sections.json').write_text(json.dumps({'rear_area':rear.area(),'edge_area':bottom.area(),'rear':loops(rear),
                                            'bottom':loops(bottom),'sections':sections}))
print('Rear contact mm2',round(rear.area(),2),'Bottom mm2',round(bottom.area(),2),
      'bottom feet',len(bottom.to_polygons()),'rear regions',len(rear.to_polygons()))
