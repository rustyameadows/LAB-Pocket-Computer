"""Open on a working-display mechanical configuration with the optional trim hidden."""
from pathlib import Path
import bpy,json,sys
root=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene;code=s['panel_code']
group=bpy.data.collections['06 · Integrated squiggle carrier']
original=next(o for o in group.objects if o.name.startswith('Integrated squiggle'))
parent=original.parent
local_pose=original.matrix_basis.copy();coral=original.data.materials[0]
group.name='06 · Independent LCD carrier and retaining tape'
optional=bpy.data.collections.new('07 · Optional squiggle accessory');s.collection.children.link(optional)
black=coral.copy();black.name='Matte graphite carrier';black.diffuse_color=(.034,.039,.041,1)
bs=black.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.034,.039,.041,1)
bs.inputs['Roughness'].default_value=.45
for role,name,collection,mat in [('lcd-carrier','Independent LCD carrier',group,black),
                                 ('squiggle-accessory','Optional squiggle accessory',optional,coral)]:
    bpy.ops.wm.stl_import(filepath=str((root/'source'/f'LAB-S31-{code}-{role}-installed-r6.stl').resolve()))
    obj=bpy.context.object
    for coll in list(obj.users_collection):coll.objects.unlink(obj)
    collection.objects.link(obj);obj.name=name;obj.parent=parent;obj.matrix_basis=local_pose.copy();obj.data.materials.append(mat)
bpy.data.objects.remove(original,do_unlink=True)
optional.hide_viewport=True;optional.hide_render=True
fit=json.loads((root/'validation/fit-r6.json').read_text())[code];s['carrier_face_z']=fit['carrier_top_z_mm'];s['accessory_face_z']=fit['trim_face_z_mm']
bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str((root/'blender'/f'LAB-S31-{code}-independent-display-r6.blend').resolve()),compress=True)
