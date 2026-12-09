# Ben as Human Generator makes him, using only HumGen V4's own API (no kit / BF_* overrides).
# blender -b [IN.blend] -P hg_best.py      env: HGMODE pure|best|v31, HG_CONTENT, HGOUT, HGSET (json overrides)
#   pure : Nico preset -> age 26, Ben's HG hair (Short Side Part, lightness 0.45), no face hair, HG Casual Weekday
#          outfit + HG sneakers, 4K skin set, hair quality high, HG SSS on, HG A-Pose. Nothing else.
#   best : pure + HumGen controls only: Pixie Messy hair (same colour), skin detail/age/stubble sliders (HGSET).
#   v31  : our m_young_caucasian_v3_1.blend (IN), true-res maps, the kit look values, same HG A-Pose.
import bpy, addon_utils, os, json, glob
MODE = os.environ.get('HGMODE', 'pure'); C = os.environ['HG_CONTENT'].rstrip('/') + '/'
OUT = os.environ['HGOUT']; LOG = {'mode': MODE}
if MODE != 'v31': bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = C
from HumGen3D import Human

BEST = dict(hair='hair/head/male/Regular/Pixie Messy.json', age=26, age_wrinkles=0.15, age_color=0.05,
            cavity_strength=0.25, normal_strength=2.0, roughness_multiplier=1.3, freckles=0.06, splotches=0.18,
            beard_shadow=0.35, mustache_shadow=0.3, hair_length=0.9,
            expression='shapekeys/expressions/Happy/happy_smile.npz', expression_strength=0.3)
BEST.update(json.loads(os.environ.get('HGSET', '{}') or '{}'))

def pose(h):
    try: h.pose.set('poses/Base Poses/HG_A_Pose.blend', context=bpy.context); LOG['pose'] = 'HG_A_Pose'
    except Exception as e: LOG['pose'] = f'failed {e}'

if MODE in ('pure', 'best'):
    h = Human.from_preset('models/male/Caucasian/Nico.json', context=bpy.context)
    h.age.set(BEST['age'] if MODE == 'best' else 26)
    h.hair.regular_hair.set(BEST['hair'] if MODE == 'best' else 'hair/head/male/Short/Short Side Part.json', context=bpy.context)
    h.hair.regular_hair.lightness.value = 0.45          # Ben's HG hair colour (build_cast)
    try: h.hair.face_hair.remove_all()
    except Exception as e: LOG['face_hair'] = str(e)
    h.clothing.outfit.set('outfits/male/Casual/Casual_Weekday.blend', context=bpy.context)
    h.clothing.footwear.set('footwear/male/Sneakers/HG_Leather_Sneakers_Male.blend', context=bpy.context)
    h.skin.texture.set('textures/male/Default 4K/Male 03.png')    # the preset's own set, at 4K
    h.skin.set_subsurface_scattering(True, context=bpy.context)
    if MODE == 'best':
        for k in ('cavity_strength', 'normal_strength', 'roughness_multiplier', 'freckles', 'splotches'):
            getattr(h.skin, k).value = BEST[k]
        h.age.age_wrinkles.value = BEST['age_wrinkles']; h.age.age_color.value = BEST['age_color']
        g = h.skin.gender_specific; g.beard_shadow.value = BEST['beard_shadow']; g.mustache_shadow.value = BEST['mustache_shadow']
        for ps in h.hair.regular_hair.particle_systems: ps.settings.child_length = BEST['hair_length']   # HG 'Hair length'
        try:
            h.expression.set(BEST['expression'])
            for k in h.expression.keys: k.value = BEST['expression_strength']
            LOG['expression'] = [(k.name, k.value) for k in h.expression.keys]
        except Exception as e: LOG['expression'] = f'failed {e}'
        LOG['best'] = BEST
    h.hair.update_hair_shader_type('accurate')           # HG guide: the accurate shader is the realistic one in Cycles
    try: h.hair.set_hair_quality('high'); LOG['hair_quality'] = 'high'
    except Exception as e: LOG['hair_quality'] = f'failed {e}'
    pose(h)
    LOG['skin'] = {k: getattr(h.skin, k).value for k in ('tone', 'redness', 'saturation', 'cavity_strength', 'normal_strength', 'roughness_multiplier', 'freckles', 'splotches')}
else:
    body = next(o for o in bpy.data.objects if o.type == 'MESH' and 'HG_Body' in o.name and any(m.type == 'PARTICLE_SYSTEM' for m in o.modifiers))
    h = Human.from_existing(body)
    # exactly what ben_finish does at render time: true-res maps from the kit tex folder by file name
    # (the cast blend packs HG maps at 1k; only files present in humgen/tex get swapped back)
    T = os.environ['KW_TEX']; n = []
    for im in list(bpy.data.images):
        if im.source != 'FILE' or im.get('kw_true'): continue
        f = os.path.join(T, os.path.basename(im.filepath.replace('\\', '/')))
        if os.path.isfile(f):
            new = bpy.data.images.load(f, check_existing=True); new.colorspace_settings.name = im.colorspace_settings.name
            new.alpha_mode = im.alpha_mode; new['kw_true'] = 1; im.user_remap(new); n.append(os.path.basename(f))
    LOG['true_res'] = n
    LOG['still_1k_packed'] = [im.name for im in bpy.data.images if im.packed_file and im.users and max(im.size) <= 1024]
    for nd in bpy.data.materials['.Human'].node_tree.nodes:      # the kit look (ben_finish render-time values)
        if nd.type == 'GROUP' and nd.node_tree and 'Skin_Tone' in nd.node_tree.name:
            for k, v in dict(Tone=0.55, Redness=0.75, Saturation=1.6).items():
                if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v
    pose(h)
LOG['hair'] = [(ps.name, ps.settings.count, ps.settings.rendered_child_count) for ps in h.objects.body.particle_systems]
LOG['missing_images'] = [im.name for im in bpy.data.images if im.source == 'FILE' and im.users and not im.packed_file and im.filepath and not os.path.isfile(bpy.path.abspath(im.filepath))]
print('HGBEST', json.dumps(LOG))
open(os.path.splitext(OUT)[0] + '_settings.json', 'w').write(json.dumps(LOG, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
