# HG guide finishing pass on the episode cast slots (13 Dec, from runpod/HUMGEN_FULL_AUDIT.md + humgen3d.com/docs/guide/*).
# Applies ONLY the HG features the cast did not use yet, within the frozen-identity rule (kindawild/cast/v11_brief.md:
# same face, hair style, skin tone, eye colour, height, build, clothes). Every value goes through HG's own API.
#   age guide  : grey hair -> hair AND eyebrow lightness 3-4, eyebrow redness ~0.5, hair redness 0 (old cast only)
#   skin guide : splotches across the body (age spots) for the 70+ cast; makeup layer (female) kept natural
#                (cast_plan.md: "natural lips, no heavy make-up") = low lipstick / blush opacity in natural tones
#   eyes guide : sclera colour slightly warm for the 70+ cast (iris unchanged = frozen eye colour)
# Run: BLENDER_USER_SCRIPTS=<dir with addons/HumGen3D> HG_CONTENT=<content> blender -b SLOT.blend -P hg_cast_finish.py -- REPORT.json
import bpy, addon_utils, os, sys, json
addon_utils.enable('HumGen3D', default_set=True)
bpy.context.preferences.addons['HumGen3D'].preferences.filepath_ = os.environ.get('HG_CONTENT', '/tmp/hg/content').rstrip('/') + '/'
from HumGen3D import Human
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); h = Human.from_existing(rig)
slot = os.path.splitext(os.path.basename(bpy.data.filepath))[0]; old = slot.split('_')[1] == 'old'; fem = h.gender == 'female'
R = dict(slot=slot, gender=h.gender, old=old, before={}, after={}, notes=[])
def v(x):
    x = x.value
    return [round(c, 3) for c in x] if hasattr(x, '__len__') else round(x, 3)
def snap(k):
    d = R[k]; hr = h.hair
    for n, part in (('hair', hr.regular_hair), ('brows', hr.eyebrows)):
        for a in ('lightness', 'redness', 'salt_and_pepper'):
            try: d[f'{n}.{a}'] = v(getattr(part, a))
            except Exception as e: d[f'{n}.{a}'] = f'n/a {e}'
    d['skin.splotches'] = v(h.skin.splotches); d['eyes.sclera'] = v(h.eyes.sclera_color); d['eyes.iris'] = v(h.eyes.iris_color)
    if fem:
        gs = h.skin.gender_specific
        for a in ('lipstick_opacity', 'lipstick_color', 'blush_opacity', 'blush_color', 'foundation_amount', 'eyeliner_opacity'):
            d[f'makeup.{a}'] = v(getattr(gs, a))
snap('before')
if old:
    hl = h.hair.regular_hair.lightness.value
    if hl >= 2.0:     # already grey on the head: brows follow the HG age-guide values
        h.hair.eyebrows.lightness.value = max(3.0, min(4.0, hl)); h.hair.eyebrows.redness.value = 0.5
        h.hair.regular_hair.redness.value = 0.0
        R['notes'].append('grey hair: eyebrows matched to HG age guide (lightness 3-4, redness 0.5), hair redness 0')
    else:             # dark hair at 70: HG guide's "greying" = Salt and Pepper, brows a little lighter
        h.hair.regular_hair.salt_and_pepper.value = max(h.hair.regular_hair.salt_and_pepper.value, 0.35)
        h.hair.eyebrows.salt_and_pepper.value = max(h.hair.eyebrows.salt_and_pepper.value, 0.25)
        R['notes'].append('dark hair at 70: HG greying via Salt and Pepper (hair 0.35, brows 0.25)')
    h.skin.splotches.value = max(h.skin.splotches.value, 0.3)
    s = list(h.eyes.sclera_color.value); h.eyes.sclera_color.value = (s[0], s[1] * 0.975, s[2] * 0.93, s[3])
    R['notes'].append('70+: splotches 0.3 (age spots), sclera slightly warm')
if fem:
    gs = h.skin.gender_specific
    if os.environ.get('HG_FIX_COLORS'):  # 13 Dec first pass changed the colours; HG's own lipstick/blush colours are kept
        gs.lipstick_color.value = (0.31, 0.092, 0.073, 1.0); gs.blush_color.value = (0.553, 0.139, 0.109, 1.0)
    gs.lipstick_opacity.value = 0.18 if not old else 0.14             # HG's own colours, low opacity = natural lips
    gs.blush_opacity.value = 0.10
    R['notes'].append('female: natural lip and cheek colour through HG makeup layer (no heavy make-up)')
snap('after')
bpy.ops.wm.save_mainfile(compress=True)
json.dump(R, open(sys.argv[sys.argv.index('--') + 1], 'w'), indent=1); print('FINISH', json.dumps(R['notes']))
