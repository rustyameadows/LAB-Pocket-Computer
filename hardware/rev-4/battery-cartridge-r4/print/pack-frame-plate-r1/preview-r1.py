from pathlib import Path
import bpy,json,sys
from mathutils import Vector
pack,folder=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=.001
def mat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.52
 return m
plastic=mat('Generic matte white PLA',(.76,.75,.72))
for item in json.loads((folder/'positions.json').read_text()):
 bpy.ops.wm.stl_import(filepath=str(pack/item['file']))
 o=bpy.context.object;o.name=item['name'];o.data.materials.append(plastic)
 dx,dy,dz=item['offset'];o.location=(dx-128,dy-128,dz)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-1.6))
bed=bpy.context.object;bed.dimensions=(256,256,3.15)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
rim=bed.modifiers.new('Plate edge','BEVEL');rim.width=.9;rim.segments=4
bed.data.materials.append(mat('Textured PEI plate',(.085,.09,.09)))
bpy.ops.mesh.primitive_plane_add(size=2700,location=(0,0,-3.19))
bpy.context.object.data.materials.append(mat('Studio',(.21,.23,.24)))
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(pos,energy,size,color):
 d=bpy.data.lights.new('Softbox','AREA');d.energy=energy;d.size=size;d.color=color
 o=bpy.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=pos;aim(o,(0,0,0))
light((-150,-85,63),250000,49,(1,.95,.86));light((100,78,130),90000,100,(.78,.88,1))
d=bpy.data.cameras.new('Plate');d.type='ORTHO';d.ortho_scale=348;d.clip_end=2000
o=bpy.data.objects.new('Plate',d);s.collection.objects.link(o);o.location=(5,-150,480);aim(o,(0,0,1));s.camera=o
w=bpy.data.worlds.new('Studio');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.74,.79,.83,1);w.node_tree.nodes['Background'].inputs[1].default_value=.15;s.world=w
s.view_settings.look='AgX - Medium High Contrast';s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=16
s.render.resolution_x=1280;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.filepath=str(folder/'plate.png');bpy.ops.render.render(write_still=True)
