# NEW8 gallstones patient slot (South Asian look, about 55): HumGen starting human Middle Eastern 'Cole' through HumGen's own
# preset (skin, eyes, hair, moustache, outfit, footwear untouched), 4K skin + SSS on (HUMGEN_MANUAL_RULES), HumGen's own
# age slider 70 -> 55 (the brief's age), HG outfit Relaxed_Office + HG leather sneakers (not worn by any named main), then HG's facial rig (ARKit keys) and the rest pose, like hg_cast_epslot.py.
#   blender -b -P hg_new8_slot.py -- <out.blend>      env: HG_CONTENT
import bpy, addon_utils, os, sys, json
C = os.environ['HG_CONTENT'].rstrip('/') + '/'
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = C
from HumGen3D import Human
PRE = 'models/male/Middle Eastern/Cole.json'; src = json.load(open(C + PRE))
d = json.loads(json.dumps(src))   # only HG's own preset 'set' fields for clothes (the preset has none)
d['clothing'] = {'outfit': {'set': 'outfits/male/Casual/Relaxed_Office.blend'}, 'footwear': {'set': 'footwear/male/Sneakers/HG_Leather_Sneakers_Male.blend'}}
tdir = C + 'models/male/_kwcast'; os.makedirs(tdir, exist_ok=True); tp = 'models/male/_kwcast/new8_cole.json'; json.dump(d, open(C + tp, 'w'))
h = Human.from_preset(tp, context=bpy.context); os.remove(C + tp)
tex = (src['skin'].get('texture.set') or '').replace('\\', '/')
if '4K' not in tex: tex = f"textures/male/Default 4K/{os.path.basename(tex)}"
try: h.skin.texture.set(tex)
except Exception as e: print('NEW8SLOT texture error', e)
h.skin.set_subsurface_scattering(True, context=bpy.context)
a0 = h.age._current
h.age.set(55)
rig = h.objects.rig
for pb in rig.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
h.expression.load_facial_rig(context=bpy.context)
body = h.objects.body; ks = [k.name for k in body.data.shape_keys.key_blocks]
need = ('jawOpen', 'mouthSmile_L', 'eyeBlink_L', 'browInnerUp', 'cheekPuff')
print('NEW8SLOT age', a0, '->55 keys', len(ks), 'arkit', all(n in ks for n in need), 'facial_rig', body.get('facial_rig'),
      'objs', [o.name for o in bpy.data.objects if o.type == 'MESH'], flush=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--') + 1], compress=True)
