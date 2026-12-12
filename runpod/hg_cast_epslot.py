# Episode copy of a named HumGen cast file for the Kinda Wild kit (heads_hg.py): same character, plus what the kit needs and
# the old cast slots had: HumGen's own facial rig (ARKit face keys, 'facial_rig' = 1; HG resets the 1-click expressions when
# it loads), rest pose (the kit poses every bone itself).
#   blender -b <named>.blend -P hg_cast_epslot.py -- <out.blend>      env: HG_CONTENT
import bpy, addon_utils, os, sys
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ['HG_CONTENT'].rstrip('/') + '/'
from HumGen3D import Human
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); h = Human.from_existing(rig)
for pb in rig.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
h.expression.load_facial_rig(context=bpy.context)
body = h.objects.body; ks = [k.name for k in body.data.shape_keys.key_blocks]
need = ('jawOpen', 'mouthSmile_L', 'eyeBlink_L', 'browInnerUp', 'cheekPuff')
print('EPSLOT keys', len(ks), 'arkit', all(n in ks for n in need), 'facial_rig', body.get('facial_rig'), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--') + 1], compress=True)
