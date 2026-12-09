# Swap a HumGen character's head hair using HumGen's OWN tools (V4 API), keep the hair colour.
# Run: BLENDER_USER_SCRIPTS=<dir with addons/HumGen3D> blender -b IN.blend -P ben_hair_hg.py
# Env: HG_CONTENT  HumGen content folder (needs hair/head/*.blend + hair/head/<gender>/<cat>/*.json)
#      HGHAIR      preset json relative to content, e.g. 'hair/head/male/Regular/Pixie Messy.json'
#      HGLEN       HumGen hair-length factor (scales each new system's child_length, as HG's length slider) default 1
#      HGOUT       output .blend
import bpy, addon_utils, os, json
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ['HG_CONTENT'].rstrip('/') + '/'
from HumGen3D import Human

body = next(o for o in bpy.data.objects if o.type == 'MESH' and 'HG_Body' in o.name and o.modifiers and
            any(m.type == 'PARTICLE_SYSTEM' for m in o.modifiers))
h = Human.from_existing(body)
rh = h.hair.regular_hair
keys = ['lightness', 'redness', 'roughness', 'salt_and_pepper', 'root_lightness', 'root_redness']
keep = {}
for k in keys:
    try: keep[k] = getattr(rh, k).value
    except Exception as e: print('HGHAIR read', k, e)
# v3.1 also set Random Color on the hair principled node; keep every BSDF/group default on the hair material
mat = next((m for m in bpy.data.materials if m.name.startswith('.HG_Hair_Head')), None)
extra = {}
if mat and mat.use_nodes:
    for n in mat.node_tree.nodes:
        for i in n.inputs:
            if hasattr(i, 'default_value') and not i.is_linked:
                try: extra[(n.name, i.identifier)] = tuple(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value
                except Exception: pass
before = [ps.name for ps in body.particle_systems]
rh.set(os.environ['HGHAIR'], context=bpy.context)
for k, v in keep.items():
    try: getattr(rh, k).value = v
    except Exception as e: print('HGHAIR write', k, e)
mat2 = next((m for m in bpy.data.materials if m.name.startswith('.HG_Hair_Head')), None)
if mat2 and mat2.use_nodes:
    for (nn, ident), v in extra.items():
        n = mat2.node_tree.nodes.get(nn)
        if not n: continue
        for i in n.inputs:
            if i.identifier == ident and not i.is_linked:
                try: i.default_value = v
                except Exception: pass
L = float(os.environ.get('HGLEN', '1'))
new = []
for ps in rh.particle_systems:
    ps.settings.child_length = min(1.0, ps.settings.child_length * L) if L <= 1 else ps.settings.child_length * L
    new.append(dict(name=ps.name, guides=ps.settings.count, children=ps.settings.rendered_child_count,
                    child_length=round(ps.settings.child_length, 3)))
info = dict(preset=os.environ['HGHAIR'], hglen=L, colour_kept=keep, before=before,
            after=[ps.name for ps in body.particle_systems], hair_systems=new,
            hair_material=mat2.name if mat2 else None)
print('HGHAIR', json.dumps(info))
out = os.environ['HGOUT']
open(os.path.splitext(out)[0] + '_hair.json', 'w').write(json.dumps(info, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
