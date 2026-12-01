"""Branch-only cast proof. Stills: only=9,27,45,63,81,99,117.

Writes stills and a machine-readable audit, never a character file or a Short.
For fixed v1.3 Ben, use the local private cast and the ff4f96b kit overlay.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
if os.environ.get('CHILD_KW_REAL_DIR'):
    sys.path.insert(0, os.environ['CHILD_KW_REAL_DIR'])

import bpy
from mathutils import Matrix, Vector as V
import kwkit as KW
import kwrun
import person as P
import mpfb_child_shape
import mpfb_child_look
import mpfb_child_pose
import wardrobe_kw
import heads_hg
import sets_kw


ep = KW.Episode('ep_mpfb_child', voice_lines=['MPFB cast comparison.'], duration=5.38)
ep.dev = True
KW.SPOTS['street']['child_proof_right'] = ('stand', (.37, 0.), 0., 0.)
KW.SPOTS['street']['child_proof_left'] = ('stand', (-.37, 0.), 0., 0.)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young',
                race='caucasian', hair='short02', tee='teal')
child = ep.person('MPFB Boy', 'civilian', 'mpfb-child-test', gender='m',
                  age='kid', race='caucasian', hair='short02')
for i, (name, set_name) in enumerate((
    ('front', 'street'), ('bench', 'street'), ('face', 'room'),
    ('hand_right', 'street'), ('hand_left', 'street'), ('smile', 'room'),
    ('surprise', 'room'),
)):
    base = 'sit' if name == 'bench' else 'stand'
    spot = 'child_proof_right' if i == 0 else ('bench' if base == 'sit' else 'stand')
    cast = {child: KW.pose(base, at=spot,
                           face='neutral', blink=False)}
    if i == 0:
        cast[ben] = KW.pose('stand', at='child_proof_left', face='calm', blink=False)
    ep.shot(i * .75, name, set=set_name, cast=cast,
            cam=KW.cam.wide(child, side=0, push=0))

CORE = Path(P.MP)
PACK = Path(P.UD)
ARCHIVES = {
    'mpfb.zip': ('GPLv3 add-on code; CC0 core art and targets',
                 'https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip'),
    'assets.zip': ('CC0 MakeHuman system assets',
                   'https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip'),
}
ART = {}
FACE_MAP = {
    'eyeBlinkLeft': 'eye-left-closure',
    'eyeBlinkRight': 'eye-right-closure',
    'jawOpen': 'mouth-open',
    'mouthPucker': 'mouth-pursing',
    'mouthSmile_bilateral_approximation': 'mouth-corner-puller',
    'eyeWideLeft': 'eye-left-opened-up',
    'eyeWideRight': 'eye-right-opened-up',
    'browInnerUpLeft': 'eyebrows-left-inner-up',
    'browInnerUpRight': 'eyebrows-right-inner-up',
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def art(root, path):
    path = Path(path)
    label = 'system' if root == PACK else 'core'
    rel = str(path.resolve().relative_to(root.resolve()))
    ART[f'{label}/{rel}'] = sha(path)
    return str(path)


def body_vertices(h, evaluated=False):
    if evaluated:
        ev = h.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return [ev.matrix_world @ v.co for v in ev.data.vertices]
    group = h.vertex_groups['body'].index
    # Raw body group excludes hidden fitting and joint helpers.
    return [h.matrix_world @ v.co for v in h.data.vertices
            if any(g.group == group and g.weight > .5 for g in v.groups)]


def zspan(verts):
    return min(v.z for v in verts), max(v.z for v in verts)


def require_asset(relative):
    p = PACK / relative
    if not p.is_file():
        raise FileNotFoundError(f'Missing CC0 system asset {relative}')
    for f in sorted(p.parent.iterdir()):
        if f.is_file():
            art(PACK, f)
    return str(p)


def make_child(name, upgrade_look=True):
    before = set(bpy.data.objects)
    macro = P.TargetService.get_default_macro_info_dict()
    macro.update(gender=1., age=.190, weight=.46, muscle=.23,
                 race={'african': 0., 'asian': 0., 'caucasian': 1.})
    h = P.HumanService.create_human(macro_detail_dict=macro)
    h.name = name
    P.TargetService.bake_targets(h)
    bpy.context.view_layer.update()
    body_group = h.vertex_groups['body'].index
    ids = {v.index for v in h.data.vertices
           if any(g.group == body_group and g.weight > .5 for g in v.groups)}
    shaping = mpfb_child_shape.apply(h, P.TargetService, lambda t:
                                    art(CORE, CORE / 'targets' / (t + '.target.gz')), ids)
    originals = shaping.pop('rest_positions_before_sculpt')
    reshape = shaping.pop('reshape')
    bpy.context.view_layer.update()
    skin = 'skins/young_caucasian_male/young_caucasian_male.mhmat'
    P.HumanService.set_character_skin(require_asset(skin), h, skin_type='ENHANCED_SSS')
    rig = P.HumanService.add_builtin_rig(h, 'default')
    assets = {}
    specs = [
        ('eyes/high-poly/high-poly.mhclo', 'Eyes'),
        ('eyebrows/eyebrow001/eyebrow001.mhclo', 'Eyebrows'),
        ('eyelashes/eyelashes01/eyelashes01.mhclo', 'Eyelashes'),
        ('hair/short02/short02.mhclo', 'Hair'),
        ('clothes/male_casualsuit04/male_casualsuit04.mhclo', 'Clothes'),
        ('clothes/shoes01/shoes01.mhclo', 'Clothes'),
        ('teeth/teeth_base/teeth_base.mhclo', 'Teeth'),
    ]
    tongues = sorted(f for f in PACK.rglob('*.mhclo') if 'tongue' in f.stem.lower())
    if tongues:
        specs.append((str(tongues[0].relative_to(PACK)), 'Tongue'))
    for rel, kind in specs:
        params = {'material_type': 'PROCEDURAL_EYES'} if kind == 'Eyes' else {}
        obj = P.HumanService.add_mhclo_asset(require_asset(rel), h, asset_type=kind, **params)
        assets[Path(rel).stem] = obj
        if kind == 'Clothes':
            group = 'Delete.' + Path(rel).stem
            if group in h.vertex_groups:
                mask = h.modifiers.new(group, 'MASK')
                mask.vertex_group, mask.invert_vertex_group = group, True
    base = h.modifiers.new('Proof subdivision', 'SUBSURF')
    base.levels, base.render_levels = 0, 1
    p = P.Person(name, rig, h, [o for o in bpy.data.objects if o not in before])
    p.assets, p.macro, p.shaping = assets, macro, shaping
    p.chin_index = shaping['chin_index']
    p.tongue_asset = str(tongues[0].relative_to(PACK)) if tongues else None
    for side in 'LR':
        t = bpy.data.objects.new(f'child_ik{side}', None)
        pole = bpy.data.objects.new(f'child_pole{side}', None)
        for o in t, pole:
            bpy.context.scene.collection.objects.link(o)
        t.location = p.bone_world(f'wrist.{side}', tail=True)
        pole.location = p.bone_world(f'lowerarm01.{side}') + V((0, .6, -.3))
        c = p.pb(f'wrist.{side}').constraints.new('IK')
        c.target, c.pole_target = t, pole
        c.chain_count, c.pole_angle, c.influence = 5, math.radians(-90), 0
        p.ik[side] = t, c, pole
    p.capture = {}
    for channel, target in FACE_MAP.items():
        keypath = CORE / 'targets/expression/units/caucasian' / f'{target}.target.gz'
        key = P.TargetService.load_target(h, art(CORE, keypath), name='proof_' + channel)
        # Target files use stock target scale; match the applied child scale.
        for a, b, co in zip(key.data, key.relative_key.data, originals):
            a.co = b.co + reshape(co + a.co - b.co) - reshape(co)
        p.capture[channel] = key
    p.upgrade = mpfb_child_look.apply(p) if upgrade_look else {}
    return p


def image_audit(p):
    found = {}
    seen = set()

    def walk(tree):
        if tree is None or tree in seen:
            return
        seen.add(tree)
        for node in tree.nodes:
            if node.type == 'GROUP':
                walk(node.node_tree)
            if node.type != 'TEX_IMAGE' or not node.image:
                continue
            im = node.image
            path = Path(bpy.path.abspath(im.filepath))
            for root in (PACK, CORE):
                if path.is_file() and path.resolve().is_relative_to(root.resolve()):
                    found[str(path.resolve().relative_to(root.resolve()))] = list(im.size)
                    art(root, path)
                    break
            else:
                raise ValueError(f'Unprovenanced image on child: {im.name} ({im.filepath})')

    for o in p.parts:
        if o.type == 'MESH':
            for slot in o.material_slots:
                if slot.material:
                    walk(slot.material.node_tree)
    return found


def tri_counts(p):
    meshes = [o for o in p.parts if o.type == 'MESH']
    subdiv = [m for o in meshes for m in o.modifiers if m.type == 'SUBSURF']

    def count():
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        counts = {}
        for o in meshes:
            me = o.evaluated_get(dg).data
            me.calc_loop_triangles()
            counts[o.name] = len(me.loop_triangles)
        return counts

    base = count()
    for m in subdiv:
        m.levels = m.render_levels
    render = count()
    for m in subdiv:
        m.levels = 0
    return {'masked_base': base, 'render_subdivision': render}


def controls(p):
    def snap(o):
        bpy.context.view_layer.update()
        return body_vertices(o, evaluated=True)

    neutral = snap(p.body)

    def delta(a, b):
        return max((x - y).length for x, y in zip(a, b))

    probe = {}
    for name, key in p.capture.items():
        key.value = 1.
        probe[name] = delta(neutral, snap(p.body))
        key.value = 0.
    oral = {label: o for label, o in p.assets.items() if 'teeth' in label or 'tongue' in label}
    baseline = {name: snap(o) for name, o in oral.items()}
    p.rot('jaw', (12., 0., 0.))
    bone_probe = {'body': delta(neutral, snap(p.body))}
    bone_probe.update({name: delta(baseline[name], snap(o)) for name, o in oral.items()})
    p.rot('jaw', (0, 0, 0))
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    return {
        'key_peak_body_displacement_m_at_weight_1': probe,
        'jaw_bone_peak_displacement_m_at_local_x_12_deg': bone_probe,
        'stock_faceunits01_discovered': FaceService.is_faceunits01_installed(),
        'stock_viseme_files_in_system_pack': [str(f.relative_to(PACK))
                                              for f in PACK.rglob('*viseme*') if f.is_file()][:20],
        'face_bones': sorted(b.name for b in p.rig.data.bones if re.match(
            r'jaw|eye\.|tongue|oris|oculi|orbicularis|risorius|levator|temporalis', b.name)),
        'finger_bones': sorted(b.name for b in p.rig.data.bones if
                               b.name.startswith(('finger', 'metacarpal'))),
    }


def build_hook(rt):
    p = rt.actors[child].p
    assert getattr(rt.actors[ben].p, 'hg', None) is not None, 'Ben must use the private Human Generator cast'
    rt.reset(p)
    rt.rig_at(p, (0, 0, 0), 0)
    bpy.context.view_layer.update()
    points = body_vertices(p.body)
    lo, hi = zspan(points)
    chin = (p.body.matrix_world @ p.body.data.vertices[p.chin_index].co).z
    eye = (p.bone_world('eye.L') + p.bone_world('eye.R')) / 2
    segments = {}
    for side in 'LR':
        path = [p.bone_world(f'{b}.{side}') for b in
                ('upperarm01', 'lowerarm01', 'wrist')]
        segments[side] = {
            'arm_m': (path[0] - path[1]).length + (path[1] - path[2]).length,
            'leg_m': (p.bone_world(f'upperleg01.{side}') - p.bone_world(f'lowerleg01.{side}')).length
                   + (p.bone_world(f'lowerleg01.{side}') - p.bone_world(f'foot.{side}')).length,
            'hand_m': (path[2] - p.bone_world(f'finger3-3.{side}', tail=True)).length,
            'foot_m': (p.bone_world(f'foot.{side}') - p.bone_world(f'toe2-3.{side}', tail=True)).length,
        }
    d = {'blender': bpy.app.version_string, 'macro': p.macro,
         'stature_m': hi - lo, 'rest_floor_z_m': lo, 'crown_z_m': hi,
         'chin_profile_estimate_z_m': chin, 'head_length_estimate_m': hi - chin,
         'chin_vertex_index': p.chin_index, 'shape_stages': p.shaping,
         'head_fraction_estimate': (hi - chin) / (hi - lo),
         'eye_fraction_above_chin': (eye.z - chin) / (hi - chin),
         'shoulder_joint_width_m': (p.bone_world('upperarm01.L') - p.bone_world('upperarm01.R')).length,
         'joint_segment_lengths': segments, 'look': p.upgrade,
         'tongue_asset': p.tongue_asset, 'assets': sorted(p.assets),
         'controls': controls(p), 'triangle_counts': tri_counts(p),
         'texture_dimensions_px': image_audit(p), 'art_files_sha256': ART,
         'archive_downloads': {f: {'licence': licence, 'url': url,
                                  'sha256': sha(Path('mpfb_cache') / f)}
                               for f, (licence, url) in ARCHIVES.items()
                               if (Path('mpfb_cache') / f).is_file()},
         'render': {'samples': rt.S.cycles.samples, 'pct': rt.S.render.resolution_percentage,
                    'engine': rt.S.render.engine,
                    'ben_private_asset_ref': os.environ.get('CHILD_BEN_REF', 'v1.2'),
                    'kit_pose_mode': os.environ.get('KW_CAST', 'v1.1')}}
    for rel in ('rigs/standard/rig.default.json', 'rigs/standard/weights.default.json'):
        art(CORE, CORE / rel)
    Path(sys.argv[-3], 'child_audit.json').write_text(json.dumps(d, indent=2) + '\n')
    print('Saved child_audit.json', flush=True)


def add_eye_lights(rt, p):
    p.trial_lights = []
    eye = p.assets['high-poly']
    receivers = bpy.data.collections.new('child_eye_only_receivers')
    receivers.objects.link(eye)
    for name, shape, sx, sy, power, off in (
        ('cornea catchlight', 'DISK', .065, .065, 1.8, (-.14, -.35, .12)),
        ('lower eye glint', 'RECTANGLE', .080, .012, .27, (.12, -.27, -.085)),
    ):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.shape, ld.size, ld.size_y, ld.energy = shape, sx, sy, power
        ob = bpy.data.objects.new(name, ld)
        rt.S.collection.objects.link(ob)
        ob.light_linking.receiver_collection = receivers
        p.trial_lights.append((ob, V(off)))


def frame_hook(rt, _t):
    name = ep.shot_at(_t).name
    p = rt.actors[child].p
    origin = p.rig.matrix_world.translation
    up = V((0, 0, 1))
    direction = V((0, -1, 0))
    lens, angle, dz = 55., 0., 0.
    if name == 'front':
        target, distance = V((0, 0, .91)), 3.22
    elif name == 'bench':
        target, distance, angle = origin + V((0, -.18, .64)), 2.66, 27.
    elif name.startswith('hand'):
        side = 'L' if name.endswith('left') else 'R'
        wrist = p.bone_world(f'wrist.{side}')
        tip = p.bone_world(f'finger3-3.{side}', tail=True)
        target, distance, angle = wrist.lerp(tip, .56), .39, 34. if side == 'L' else -34.
        dz = .025
    else:
        eyes = (p.bone_world('eye.L') + p.bone_world('eye.R')) / 2
        target, distance, angle = eyes + V((0, -.031, -.021)), .63, 8.
    direction = Matrix.Rotation(math.radians(angle), 3, 'Z') @ direction
    rt.set_cam(target + distance * direction + up * dz, target, up, lens, 8., target)
    rt.CAM.data.dof.use_dof = False
    if not hasattr(p, 'trial_lights'):
        # Reflection links only to the ocular mesh; not a second face key.
        add_eye_lights(rt, p)
    eyes = (p.bone_world('eye.L') + p.bone_world('eye.R')) / 2
    for o, off in p.trial_lights:
        o.hide_render = name not in ('face', 'smile', 'surprise')
        o.location = eyes + off
        o.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()


def pose_hook(rt, t):
    p = rt.actors[child].p
    shot = ep.shot_at(t)
    seat = None
    bench = bpy.data.objects.get('painted_wooden_bench')
    if bench is not None:
        # The existing street layout shows the rear of this asset from -Y.
        # Face the seat toward the child only in the seated proof shot.
        if not hasattr(p, 'bench_matrix'):
            p.bench_matrix = bench.matrix_world.copy()
            p.bench_centre = sum((p.bench_matrix @ V(v) for v in bench.bound_box), V()) / 8
        pivot = Matrix.Translation(p.bench_centre)
        bench.matrix_world = (pivot @ Matrix.Rotation(math.pi, 4, 'Z') @ pivot.inverted()
                              @ p.bench_matrix if shot.name == 'bench' else p.bench_matrix)
        bpy.context.view_layer.update()
    if shot.name == 'bench':
        try:
            import real_body
            origin = p.rig.matrix_world.translation
            # The imported mesh has horizontal boards at ~.21 (shelf) and
            # ~.65 m (seat); the generic street preset is for a .46 m seat.
            seat = real_body.find_seat((origin.x, origin.y), face=(0., -1.), hint=.65)
        except ImportError:
            pass
    p.pose_audit = mpfb_child_pose.settle(p, rt.actors[child], shot.name == 'bench', seat)
    mpfb_child_pose.expressions(p, shot.name)


def audit_pose(rt, frame):
    p = rt.actors[child].p
    out = dict(p.pose_audit)
    try:
        import numpy as np
        from snugfit_kw import clip_check, visible_mask
        visible = visible_mask(p.body)
        covered_group = p.body.vertex_groups.get('Delete.male_casualsuit04')
        covered = np.array([v.index for v in p.body.data.vertices if
                            any(g.group == covered_group.index and g.weight > .5 for g in v.groups)])
        raw = clip_check(p.body, p.assets['male_casualsuit04'], frame, frame,
                         cov=covered, visible=visible)
        out['clip_check'] = {k: raw[k] for k in
                             ('worst_mm', 'inside', 'vis_worst_mm', 'vis_inside', 'poke_mm', 'poke')}
    except Exception as e:
        out['clip_error'] = str(e)
    return out


def render():
    assert os.environ.get('ONLY') and os.environ.get('KW_HEADS') == 'humgen'
    assert getattr(ep, 'dev', False)
    stock_person, stock_skin, stock_flush, stock_graft = (
        wardrobe_kw.person, sets_kw.skin, sets_kw.flush, heads_hg.graft)
    wardrobe_kw.person = lambda name, *a, **k: (
        make_child(name) if name == child.name else stock_person(name, *a, **k))
    sets_kw.skin = lambda p, *a, **k: None if p.name == child.name else stock_skin(p, *a, **k)
    sets_kw.flush = lambda p, *a, **k: None if p.name == child.name else stock_flush(p, *a, **k)
    heads_hg.graft = lambda rt, ra, role: (
        None if ra.a is child else stock_graft(rt, ra, role))
    ep.build_hook, ep.frame_hook, ep.pose_hook = build_hook, frame_hook, pose_hook
    if os.environ.get('KW_REAL'):
        import real_face
        import real_body
        os.environ['KW_REAL_FACE'] = '1'
        os.environ['KW_FACECAP'] = '0'
        assert real_face.install(ep)
        real_body.install(ep, who={'Ben'})
    os.environ['KW_RES'] = '1160x1160'
    try:
        out = Path(sys.argv[-3])
        out.mkdir(parents=True, exist_ok=True)
        rt = kwrun.Runtime(ep)
        rt.build()
        poses = {}
        for f in map(int, os.environ['ONLY'].split(',')):
            rt.S.frame_set(f)
            rt.update(f / KW.FPS)
            poses[str(f)] = audit_pose(rt, f)
            rt.S.render.filepath = str(out / f'f{f:04d}.png')
            bpy.ops.render.render(write_still=True)
        (out / 'pose_audit.json').write_text(json.dumps(poses, indent=2) + '\n')
    finally:
        wardrobe_kw.person, sets_kw.skin, sets_kw.flush, heads_hg.graft = (
            stock_person, stock_skin, stock_flush, stock_graft)


if __name__ == '__main__':
    render()
