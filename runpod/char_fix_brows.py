# Daily character fix (runpod/CHAR_DAILY_LOG.md): eyebrow colour matched to the head hair with HumGen's own eyebrow
# colour fields (h.hair.eyebrows.lightness / redness / hue = the Eyebrows panel in HG). One change only.
#   blender -b IN.blend -P char_fix_brows.py      env: OUT (blend), LOGJ (json), HGFIX_DRY=1 (only print)
import bpy, addon_utils, os, json
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ['HG_CONTENT'].rstrip('/') + '/'
from HumGen3D import Human
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
h = Human.from_existing(rig)
rh, eb = h.hair.regular_hair, h.hair.eyebrows
log = {'before': {k: round(getattr(eb, k).value, 4) for k in ('lightness', 'redness', 'hue')},
       'head_hair': {k: round(getattr(rh, k).value, 4) for k in ('lightness', 'redness', 'hue')}}
for k in ('lightness', 'redness', 'hue'): getattr(eb, k).value = getattr(rh, k).value
log['after'] = {k: round(getattr(eb, k).value, 4) for k in ('lightness', 'redness', 'hue')}
m = h.objects.body.data.materials[eb._mat_idx]; n = m.node_tree.nodes['HG_Hair']
log['material'] = m.name; log['node_values'] = {k: round(n.inputs[k].default_value, 4) for k in ('Lightness', 'Redness', 'Hue')}
print('BROWFIX', json.dumps(log), flush=True)
if os.environ.get('LOGJ'): json.dump(log, open(os.environ['LOGJ'], 'w'), indent=1)
if os.environ.get('OUT'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT'], compress=True)
