# Convert the Quaternius UAL Standard glb (CC0) to HG clips with HG's own converter.
# Run: blender -b --python runpod/hg_anim_convert.py   (edit GLB / OUT / HG paths below)
# Wrapper: load Quaternius UAL Standard glb (Rigify DEF- bones, rig 'Rig'), strip glTF '_Rig' action suffix, run HG converter unchanged.
import bpy, sys, runpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30  # before import so glTF seconds map to 30 fps frames
bpy.ops.import_scene.gltf(filepath='/tmp/hgaudit/q/AnimationLibrary_Godot_Standard.glb')
for a in bpy.data.actions:
    if a.name.endswith('_Rig'): a.name = a.name[:-4]
rig = bpy.data.objects['Rig']
rig.animation_data_create()
# glTF importer puts actions in NLA tracks; clear so the converter's active action drives the rig
for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
# check rest == T-pose: compare A_TPose frame to rest
rig.animation_data.action = bpy.data.actions['A_TPose']; bpy.context.scene.frame_set(0)
import math
for b in ('DEF-upper_arm.L','DEF-forearm.L','DEF-hand.L','DEF-thigh.L'):
    pb = rig.pose.bones[b]; q=(pb.matrix.to_3x3() @ pb.bone.matrix_local.to_3x3().inverted()).to_quaternion()
    print('TPOSE_VS_REST', b, round(math.degrees(q.angle),1))
sys.argv = ['x', '--', '/tmp/hgaudit/clips']
runpy.run_path('/tmp/hgsrc/HumGen3D/scripts/convert_animation_library.py', run_name='__main__')
