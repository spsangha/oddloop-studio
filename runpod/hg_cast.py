# Build ONE HumGen cast character with Human Generator's own API, following runpod/HUMGEN_MANUAL_RULES.md.
#   blender -b -P hg_cast.py      env: HG_CONTENT, SLUG (entry in hg_cast_plan.json), OUTD, HGPOSE (optional)
# Writes OUTD/<slug>.blend (the character), OUTD/<slug>_ref.blend (HumGen default of the same starting human, for the Lab
# gate; never uploaded) and OUTD/<slug>_settings.json (everything set + the rule checks).
# Method: the starting human's own preset JSON, with ONLY the hair / facial hair / outfit / footwear 'set' entries filled
# from the plan, is loaded through Human.from_preset (HumGen applies skin, eyes, age, body, face, hair colours itself).
import bpy, addon_utils, os, json, sys
C = os.environ['HG_CONTENT'].rstrip('/') + '/'; SLUG = os.environ['SLUG']; OUTD = os.environ['OUTD']
POSE = os.environ.get('HGPOSE', 'poses/DPL Base Retargeting/Base IA Pose.blend')
plan = {c['slug']: c for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hg_cast_plan.json')))}
P = plan[SLUG]; LOG = dict(slug=SLUG, preset=P['preset'], plan={k: P.get(k) for k in ('hair', 'face_hair', 'outfit', 'footwear')})
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('HumGen3D', default_set=True)
prefs = bpy.context.preferences.addons['HumGen3D'].preferences; prefs.filepath_ = C
from HumGen3D import Human
BEST = dict(age=26, age_wrinkles=0.15, age_color=0.05, cavity_strength=0.25, normal_strength=2.0, roughness_multiplier=1.3,
            freckles=0.06, splotches=0.18, beard_shadow=0.35, mustache_shadow=0.3, hair_length=0.9,
            expression='shapekeys/expressions/Happy/happy_smile.npz', expression_strength=0.3)   # Ben, 10 Dec (hg_best.py best)
src = json.load(open(C + P['preset']))
# 1 HumGen default of this starting human (Lab reference): the untouched preset
NOREF = P.get('group') == 'outfit'
ref = Human.from_preset(P['preset'], context=bpy.context)
LOG['default_skin'] = {k: round(getattr(ref.skin, k).value, 4) for k in ('tone', 'redness', 'saturation', 'normal_strength', 'roughness_multiplier')}
def sss(hh): return round(next(n for n in hh.skin.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Subsurface Weight'].default_value, 3)
LOG['default_sss'] = sss(ref)
if not NOREF: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, SLUG + '_ref.blend'), compress=True)
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('HumGen3D', default_set=True); prefs = bpy.context.preferences.addons['HumGen3D'].preferences; prefs.filepath_ = C
# 2 the character: same preset, plan items written into HumGen's own preset fields
d = json.loads(json.dumps(src)); hd = d['hair']
hd.setdefault('regular_hair', {})['set'] = P['hair']
if P.get('ben'): hd['regular_hair']['lightness'] = 0.45                    # Ben's HG hair colour (10 Dec)
if isinstance(hd.get('face_hair'), dict): hd['face_hair']['set'] = P.get('face_hair')
d['clothing'] = {'outfit': {'set': P['outfit']}, 'footwear': {'set': P['footwear']}}
g = P['gender']; tdir = os.path.join(C, 'models', g, '_kwcast'); os.makedirs(tdir, exist_ok=True)
tp = os.path.join('models', g, '_kwcast', SLUG + '.json'); json.dump(d, open(C + tp, 'w'))
h = Human.from_preset(tp, context=bpy.context)
os.remove(C + tp)
if not P['hair'] is None and not h.hair.regular_hair.particle_systems: LOG['hair_error'] = 'no head hair after preset'
if P.get('face_hair') and not h.hair.face_hair.particle_systems:              # presets without face-hair colour data
    try: h.hair.face_hair.set(P['face_hair'], context=bpy.context)
    except Exception as e: LOG['face_hair_error'] = str(e)
# skin: HumGen default values at 4K, SSS on (guide: "Enable this for the most photorealism")
tex = (src['skin'].get('texture.set') or '').replace('\\', '/')
if '4K' not in tex: tex = f"textures/{g}/Default 4K/{os.path.basename(tex)}"
try: h.skin.texture.set(tex)
except Exception as e: LOG['texture_error'] = str(e)
h.skin.set_subsurface_scattering(True, context=bpy.context)
if P.get('ben'):
    h.age.set(BEST['age'])
    for k in ('cavity_strength', 'normal_strength', 'roughness_multiplier', 'freckles', 'splotches'): getattr(h.skin, k).value = BEST[k]
    h.age.age_wrinkles.value = BEST['age_wrinkles']; h.age.age_color.value = BEST['age_color']
    gs = h.skin.gender_specific; gs.beard_shadow.value = BEST['beard_shadow']; gs.mustache_shadow.value = BEST['mustache_shadow']
    for ps in h.hair.regular_hair.particle_systems: ps.settings.child_length = BEST['hair_length']
    try:
        h.expression.set(BEST['expression'])
        for k in h.expression.keys: k.value = BEST['expression_strength']
    except Exception as e: LOG['expression_error'] = str(e)
    LOG['ben_best'] = BEST
# clothing colour: HumGen's own colour field ('Main Color' on the HG_Control node = the colour field in HG's clothing panel)
def lin(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)
LOG['recolor'] = {}
for o in h.objects:
    if not ('cloth' in o or 'shoe' in o) or o.type != 'MESH': continue
    for key, hx in (P.get('recolor') or {}).items():
        if key.lower() in o.name.lower():
            for m in o.data.materials:
                n = m.node_tree.nodes.get('HG_Control') if m and m.node_tree else None
                sock = next((i for i in n.inputs if i.name.startswith('Main Color')), None) if n else None
                if sock: sock.default_value = lin(hx); LOG['recolor'][o.name] = hx
            break
# hair: HumGen's accurate (Cycles) shader, HumGen hair quality high - nothing else touched
h.hair.update_hair_shader_type('accurate')
try: h.hair.set_hair_quality('high'); LOG['hair_quality'] = 'high'
except Exception as e: LOG['hair_quality'] = f'failed {e}'
try: h.pose.set(POSE, context=bpy.context); LOG['pose'] = POSE
except Exception as e:
    LOG['pose'] = f'failed {e}'
    try: h.pose.set('poses/Base Poses/HG_A_Pose.blend', context=bpy.context); LOG['pose'] += ' -> HG_A_Pose'
    except Exception as e2: LOG['pose'] += f' / {e2}'
# poke-through (cast_master N3 'skin through cloth 0'): body vertices with an HG cloth/shoe surface inside the skin
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def poke():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    be = h.objects.body.evaluated_get(dg); me = be.to_mesh(); M = be.matrix_world; N3 = M.to_3x3().inverted().transposed()
    vs = [(M @ v.co, (N3 @ v.normal).normalized()) for v in me.vertices]; be.to_mesh_clear(); res = {}
    for o in h.objects:
        if o.type != 'MESH' or not ('cloth' in o or 'shoe' in o): continue
        oe = o.evaluated_get(dg); bvh = BVHTree.FromObject(oe, dg)
        bb = [oe.matrix_world @ Vector(c) for c in oe.bound_box]; lo = Vector([min(c[i] for c in bb) - 0.02 for i in range(3)]); hi = Vector([max(c[i] for c in bb) + 0.02 for i in range(3)])
        oi = oe.matrix_world.inverted(); n = 0
        for p, nr in vs:
            if not all(lo[i] <= p[i] <= hi[i] for i in range(3)): continue
            hit = bvh.ray_cast(oi @ p, (oi.to_3x3() @ -nr).normalized(), 0.01)
            if hit[0] is not None and (oe.matrix_world.to_3x3() @ hit[1]).dot(nr) > 0: n += 1
        res[o.name] = n
    return res
def hgclip():   # HumGen's own clipping metric + its test threshold (tests: CLIPPING_THRESHOLD = 0.05)
    st = [(m, m.show_viewport) for m in h.objects.body.modifiers]; r = {}
    for cat in ('outfit', 'footwear'):
        try: r[cat] = round(getattr(h.clothing, cat)._calc_percentage_clipping_vertices(bpy.context), 4)
        except Exception as e: r[cat] = f'failed {e}'
        for m, v in st: m.show_viewport = v
    return r
if P.get('group') in ('outfit', 'named'):
    LOG['hgclip_standing'] = hgclip()
    LOG['poke_standing'] = poke()
    try:
        h.pose.set('poses/Sitting/HG_sitting_straight.blend', context=bpy.context); LOG['poke_seated'] = poke(); LOG['hgclip_seated'] = hgclip()
        h.pose.set(POSE, context=bpy.context)
    except Exception as e: LOG['poke_seated'] = f'failed {e}'
# record + rule checks (HUMGEN_MANUAL_RULES.md section 'Gate')
sk = {k: round(getattr(h.skin, k).value, 4) for k in ('tone', 'redness', 'saturation', 'normal_strength', 'roughness_multiplier', 'freckles', 'splotches', 'cavity_strength')}
LOG['skin'] = sk
body = h.objects.body
imgs = {im.name: list(im.size) for im in bpy.data.images if im.source == 'FILE' and im.users}
skin_tex = [n for n in imgs if any(x in n for x in ('Male ', 'Female '))]
LOG['images'] = imgs
LOG['hair_systems'] = [(ps.name, ps.settings.count, ps.settings.rendered_child_count) for ps in body.particle_systems]
LOG['clothing'] = [o.name for o in h.objects if 'cloth' in o or 'shoe' in o]
missing = [im.name for im in bpy.data.images if im.source == 'FILE' and im.users and not im.packed_file and im.filepath and not os.path.isfile(bpy.path.abspath(im.filepath))]
hm = [m for m in bpy.data.materials if m.name.startswith('.HG_Hair')]
chk = {
 'skin_texture_4k': bool(skin_tex) and all(max(imgs[n]) >= 4096 for n in skin_tex),
 'hg_full_res_maps': not [im.name for im in bpy.data.images if im.source == 'FILE' and im.users and any(x in im.filepath.replace('\\', '/') for x in ('LOW_RES', 'MEDIUM_RES', '512px', 'Default 1K'))],
 'skin_values_hg_default': P.get('ben') or all(abs(sk[k] - LOG['default_skin'][k]) < 1e-3 for k in ('tone', 'redness', 'saturation')),
 'sss_on': True,
 'hair_shader_accurate': all(m.node_tree.nodes['HG_Hair'].inputs['Fast/Accurate'].default_value == 1 for m in body.data.materials[1:4] if m and m.node_tree.nodes.get('HG_Hair')),
 'hair_quality_high': LOG['hair_quality'] == 'high',
 'outfit_and_footwear': any('cloth' in o for o in h.objects) and any('shoe' in o for o in h.objects),
 'no_missing_images': not missing,
 'pose': not LOG['pose'].startswith('failed'),
 'hg_clip_under_5pct_standing': all(isinstance(v, float) and v < 0.05 for v in (LOG.get('hgclip_standing') or {'x': 0.0}).values()),
 'recolor_applied': len(LOG['recolor']) >= (1 if P.get('recolor') else 0),
}
LOG['sss'] = sss(h); chk['sss_on'] = LOG['sss'] > 0
LOG['seated_clip_under_5pct'] = all(isinstance(v, float) and v < 0.05 for v in (LOG.get('hgclip_seated') or {'x': 0.0}).values())   # reported, not a build stop
LOG['missing_images'] = missing; LOG['checks'] = chk; LOG['checks_pass'] = all(chk.values())
open(os.path.join(OUTD, SLUG + '_settings.json'), 'w').write(json.dumps(LOG, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, SLUG + '.blend'), compress=True)
print('HGCAST', SLUG, 'checks', json.dumps(chk), flush=True)
# 18-view named mains: HumGen 1-click expressions and a library walking pose saved as variant files for the render worker
if os.environ.get('HG_NOVAR') != '1' and any(v in (P.get('views') or []) for v in ('smile', 'surprised', 'walking')):   # HG_NOVAR=1: main file only (daily fix)
    def zero_expr():
        for k in h.expression.keys: k.value = 0.0
    var = {'smile': ('expr', 'shapekeys/expressions/Happy/happy_smile.npz'), 'surprised': ('expr', 'shapekeys/expressions/Neutral/slight_surprise.npz'),
           'walking': ('pose', 'poses/Walking/HG_Walking.blend')}
    for tag, (kind, path) in var.items():
        if tag not in P['views']: continue
        try:
            if kind == 'expr':
                zero_expr(); h.expression.set(path)
                for k in h.expression.keys:
                    if os.path.basename(path)[:-4] in k.name: k.value = 1.0
            else:
                zero_expr()
                if P.get('ben'):                                                 # Ben's own 0.3 smile while walking
                    h.expression.set(BEST['expression'])
                    for k in h.expression.keys: k.value = BEST['expression_strength'] if 'happy_smile' in k.name else 0.0
                h.pose.set(path, context=bpy.context)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, f'{SLUG}__{tag}.blend'), compress=True, copy=True)
            print('HGCAST variant', tag, 'ok', flush=True)
        except Exception as e: print('HGCAST variant', tag, 'FAILED', e, flush=True)
        if kind == 'pose': h.pose.set(POSE, context=bpy.context)
