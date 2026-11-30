"""Check existing pack shells, screen carrier and a continuous straight dock insertion."""
from pathlib import Path
import json, sys
import trimesh as tm
import numpy as np
import manifold3d as m
from shapely.geometry import box,Polygon,Point
from shapely.affinity import rotate
from shapely.ops import unary_union
repo,out,dock=map(Path,sys.argv[1:4]);root=repo/'hardware/rev-4'
before=json.loads((root/'side-ports-sd-study-r1/validation/placement-data-r1.json').read_text())
after=json.loads((out/'validation/placement-r2.json').read_text())
def solid(file):
 s=tm.load_mesh(file,process=True);a=m.Manifold(m.Mesh(np.array(s.vertices,np.float32),np.array(s.faces,np.uint32)));assert a.status()==m.Error.NoError;return a
def block(x,y,z,X,Y,Z):return m.Manifold.cube((X-x,Y-y,Z-z)).translate((x,y,z))
def bounds(r):return Polygon(after[r]['polygon']).bounds
def pack_box(r,z):
 x,y,X,Y=bounds(r);return block(x-40,94.765-Y,0,X-40,94.765-y,z)
features={r:pack_box(r,h) for r,h in [('J801',3.45),('J802',3.45),('LS1',5),('LS2',5),('U11',3),('U13',2)]}
for r in ['J801','J802']:
 x,y=after[r]['xy'];x0,x1=(-15,.725) if r=='J801' else (79.275,95)
 features[r+' approach']=block(x0-40,94.765-y-6.75,0,x1-40,94.765-y+6.75,3.45)
# Every lower service part nearest to the pack gets a package-height envelope.
for r in after:
 if after[r]['side']=='rear' and 143.765<after[r]['xy'][1]<156:features[r]=pack_box(r,4)
pack_results={}
for f in [*(root/'battery-cartridge-r7/mechanical').glob('*-base-r7.stl'),*(root/'battery-cartridge-r10/mechanical').glob('*recess-r10.stl')]:
 s=solid(f);pack_results[f.name]=max(max(0.,(s^g).volume()) for g in features.values())
front=root/'battery-cartridge-r4/studies/screen-posts-r1/models'
def native_box(x,y,z,X,Y,Z):return block(141-X,28.235+y,z,141-x,28.235+Y,Z)
glass=[native_box(59.45,51.65,1.6,75.9,65.35,3.37),native_box(36.7,13,2.65,43.3,43,2.95),
       native_box(33.5,43,2.65,46.5,48.75,2.95),native_box(31.1,48.4,1.6,48.9,55.5,4.05)]
carrier={}
for suffix in ('carrier','steel-posts','flush-screws'):
 s=solid(front/f'LAB-40-{suffix}-native-r1.stl');carrier[suffix]=max(max(0.,(s^g).volume()) for g in glass)
# V4 body is in desk coordinates. Its local board coordinates are x(front), depth(rear positive), height(up).
body=solid(dock/'mechanical/LAB-40-desk-data-dock-fit-body-v4.stl').translate((0,5,-16)).rotate((12,0,0))
library=json.loads((repo/'hardware/accessories/desk-charge-dock-v3/validation/board-interface-v3.json').read_text())['rear']
overlaps={}
for v in library:
 r=v['ref']
 if r not in after or after[r]['side']!='rear':continue
 ox,oy=before[r]['xy'];nx,ny=after[r]['xy'];h=163.765-oy
 if 163.765-ny>23:continue
 wood=box(v['x0'],v['h0'],v['x1'],v['h1']);angle=after[r]['angle']-before[r]['angle']
 wood=rotate(wood,angle,origin=(40-ox,h));x,y,X,Y=wood.bounds;x+=ox-nx;X+=ox-nx;y+=oy-ny;Y+=oy-ny
 # Extrude the entire entry path upward, including the nominal seat; any intermediate interference is included.
 volume=(body^block(x,.8,y,X,.8+v['depth'],Y+32)).volume();overlaps[r]=round(max(0.,volume),7)
# Distances refer to camera neck at maximum 6.10 mm width and SD copper plated land.
def pads(ref):
 out=[]
 for p in after[ref]['pads']:
  if not p['n']:continue
  x,y=p['xy'];w,h=p['size'];out.append(rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),p['angle'],origin=(x,y)))
 return unary_union(out)
sd=pads('J4');hole=Point(7,8.265).buffer(1.05)
report={'pack_max_intersection_mm3':pack_results,'carrier_max_intersection_mm3':carrier,'dock_rear_insertion_sweep_mm3':overlaps,'J4_copper_to_H42_hole_mm':round(sd.distance(hole),3),'J4_copper_to_maximum_camera_neck_mm':round(sd.distance(box(36.95,13,43.05,36)),3),'J5_copper_to_carrier_hole_mm':round(pads('J5').distance(Point(75.2,11.265).buffer(1.15)),3),'SD_seated_projection_mm':8.25,'speaker_spacing_mm':38.0,'slot_mm':[14.5,4,.8],'slot_rear_center_mm':[43.75,13],'camera_installed_axis_x_mm':40,'nominal_flex_path_mm':25+1.5*np.pi+(48.73761-15)}
print({k:v for k,v in overlaps.items() if v>.00001},pack_results,carrier)
(out/'validation/mechanical-fit-r2.json').write_text(json.dumps(report,indent=2)+'\n')
assert max([*pack_results.values(),*carrier.values(),*overlaps.values()])<.00001,report
