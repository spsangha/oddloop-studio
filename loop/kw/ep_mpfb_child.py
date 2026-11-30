"""Branch-only cast proof. Dispatch render_kw.yml with only=9,27,45,63,81,99.

Writes stills and a machine-readable audit, never a character file or a Short.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Matrix, Vector as V
import kwkit as KW
import kwrun
import person as P
import wardrobe_kw
import heads_hg
import sets_kw


ep = KW.Episode('ep_mpfb_child', voice_lines=['MPFB cast comparison.'], duration=4.60)
ep.dev = True
KW.SPOTS['street']['child_proof_right'] = ('stand', (.37, 0.), 0., 0.)
KW.SPOTS['street']['child_proof_left'] = ('stand', (-.37, 0.), 0., 0.)
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young',
                race='caucasian', hair='short02', tee='teal')
child = ep.person('MPFB Boy', 'civilian', 'mpfb-child-test', gender='m',
                  age='kid', race='caucasian', hair='short02')
for i, (name, set_name) in enumerate((
    ('front', 'street'), ('three_quarter', 'street'), ('face', 'room'),
    ('hand_right', 'street'), ('hand_left', 'street'), ('face_shader', 'room'),
)):
    cast = {child: KW.pose('stand', at='child_proof_right' if i == 0 else 'stand',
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


def make_child(name):
    before = set(bpy.data.objects)
    macro = P.TargetService.get_default_macro_info_dict()
    macro.update(gender=1., age=.235, weight=.44, muscle=.26,
                 race={'african': 0., 'asian': 0., 'caucasian': 1.})
    h = P.HumanService.create_human(macro_detail_dict=macro)
    h.name = name
    P.TargetService.bake_targets(h)
    bpy.context.view_layer.update()
    lo, hi = zspan(body_vertices(h))
    native_stature, native_crown = hi - lo, hi
    # First still: stock age .235 gave a physically small head. Pick the chin
    # on the neutral stock body, retain the same mesh vertex for final metrics,
    # and enlarge the head before the stock rig and proxies are fitted.
    body_group = h.vertex_groups['body'].index
    chin_band = hi - .11735 * native_stature
    originals = [v.co.copy() for v in h.data.vertices]
    chin_candidates = [v for v in h.data.vertices if abs(v.co.x) < .009
                       and abs(v.co.z - chin_band) < .005
                       and any(g.group == body_group and g.weight > .5 for g in v.groups)]
    chin_vertex = min(chin_candidates, key=lambda v: v.co.y)
    chin_native = chin_vertex.co.z
    neck_blend = .065
    brow_offset = .074

    def reshape(co):
        x, y, z = co
        d = z - chin_native
        q = min(1., max(0., (d + neck_blend) / neck_blend))
        q = q*q*(3. - 2.*q)
        d = max(0., d)
        return V((x * (1. + .25*q), y * (1. + .19*q),
                  z + .23*d + .47*max(0., d - brow_offset)))

    for v, co in zip(h.data.vertices, originals):
        v.co = reshape(co)
    bpy.context.view_layer.update()
    lo, hi = zspan(body_vertices(h))
    # Uniform scene scale, not a height morph; apply before fitting rig and proxies.
    ratio = 1.33 / (hi - lo)
    for v in h.data.vertices:
        v.co *= ratio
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
    p.assets, p.macro, p.scale_factor, p.native_stature = assets, macro, ratio, native_stature
    p.chin_index = chin_vertex.index
    p.stock_chin_to_crown = native_crown - chin_native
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
            a.co = b.co + (reshape(co + a.co - b.co) - reshape(co)) * ratio
        p.capture[channel] = key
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
    assert getattr(rt.actors[ben].p, 'hg', None) is not None, 'Ben must be the actual v1.2 cast'
    rt.reset(p)
    rt.rig_at(p, (0, 0, 0), 0)
    bpy.context.view_layer.update()
    points = body_vertices(p.body)
    lo, hi = zspan(points)
    chin = (p.body.matrix_world @ p.body.data.vertices[p.chin_index].co).z
    d = {'blender': bpy.app.version_string, 'macro': p.macro,
         'stature_m': hi - lo, 'rest_floor_z_m': lo, 'crown_z_m': hi,
         'chin_profile_estimate_z_m': chin, 'head_length_estimate_m': hi - chin,
         'chin_vertex_index': p.chin_index, 'stock_chin_to_crown_m': p.stock_chin_to_crown,
         'head_fraction_estimate': (hi - chin) / (hi - lo),
         'native_stature_m': p.native_stature, 'uniform_scale': p.scale_factor,
         'tongue_asset': p.tongue_asset, 'assets': sorted(p.assets),
         'controls': controls(p), 'triangle_counts': tri_counts(p),
         'texture_dimensions_px': image_audit(p), 'art_files_sha256': ART,
         'archive_downloads': {f: {'licence': licence, 'url': url,
                                  'sha256': sha(Path('mpfb_cache') / f)}
                               for f, (licence, url) in ARCHIVES.items()},
         'render': {'samples': rt.S.cycles.samples, 'pct': rt.S.render.resolution_percentage,
                    'engine': rt.S.render.engine, 'ben_private_asset_ref': 'v1.2',
                    'kit_pose_mode': os.environ.get('KW_CAST', 'v1.1')}}
    for rel in ('rigs/standard/rig.default.json', 'rigs/standard/weights.default.json'):
        art(CORE, CORE / rel)
    Path(sys.argv[-3], 'child_audit.json').write_text(json.dumps(d, indent=2) + '\n')
    print('Saved child_audit.json', flush=True)


def shader_trial(rt, p, enabled):
    if not hasattr(p, 'trial_lights'):
        p.trial_lights, p.trial_sockets = [], []
        for mat in {s.material for s in p.body.material_slots if s.material and s.material.node_tree}:
            nt = mat.node_tree
            for g in list(nt.nodes):
                if g.type != 'GROUP' or 'Pore strength' not in g.inputs:
                    continue
                for label, val in (('Pore strength', .44), ('Clearcoat', .07)):
                    if label in g.inputs:
                        s = g.inputs[label]
                        p.trial_sockets.append((s, s.default_value, val))
                if 'Roughness' in g.inputs and not g.inputs['Roughness'].is_linked:
                    s = g.inputs['Roughness']
                    base = s.default_value
                    tex = nt.nodes.new('ShaderNodeTexNoise')
                    tex.inputs['Scale'].default_value = 14
                    mix = nt.nodes.new('ShaderNodeMapRange')
                    mix.inputs['To Min'].default_value = .36
                    mix.inputs['To Max'].default_value = .54
                    nt.links.new(tex.outputs['Fac'], mix.inputs['Value'])
                    p.trial_sockets.append((s, base, mix.outputs['Result']))
        eye = p.assets['high-poly']
        receivers = bpy.data.collections.new('child_eye_only_receivers')
        receivers.objects.link(eye)
        for name, shape, sx, sy, power, off in (
            ('cornea catchlight', 'DISK', .065, .065, 1.0, (-.14, -.35, .12)),
            ('lower eye glint proxy', 'RECTANGLE', .080, .012, .32, (.12, -.27, -.085)),
        ):
            ld = bpy.data.lights.new(name, 'AREA')
            ld.shape, ld.size, ld.size_y, ld.energy = shape, sx, sy, power
            ob = bpy.data.objects.new(name, ld)
            rt.S.collection.objects.link(ob)
            ob.light_linking.receiver_collection = receivers
            p.trial_lights.append((ob, V(off)))
    for sock, base, trial in p.trial_sockets:
        if isinstance(trial, (float, int)):
            sock.default_value = trial if enabled else base
        elif enabled and not sock.is_linked:
            sock.node.id_data.links.new(trial, sock)
        elif not enabled and sock.is_linked:
            for link in list(sock.links):
                sock.node.id_data.links.remove(link)
    center = (p.bone_world('eye.L') + p.bone_world('eye.R')) / 2
    for ob, off in p.trial_lights:
        ob.hide_render = not enabled
        ob.location = center + off
        ob.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()


def frame_hook(rt, _t):
    name = ep.shot_at(_t).name
    p = rt.actors[child].p
    origin = p.rig.matrix_world.translation
    up = V((0, 0, 1))
    direction = V((0, -1, 0))
    lens, angle, dz = 55., 0., 0.
    if name == 'front':
        target, distance = V((0, 0, .91)), 3.22
    elif name == 'three_quarter':
        target, distance, angle = origin + V((0, 0, .68)), 2.47, 35.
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
    shader_trial(rt, p, name == 'face_shader')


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
    ep.build_hook, ep.frame_hook = build_hook, frame_hook
    os.environ['KW_RES'] = '1160x1160'
    try:
        ep.run()
    finally:
        wardrobe_kw.person, sets_kw.skin, sets_kw.flush, heads_hg.graft = (
            stock_person, stock_skin, stock_flush, stock_graft)


if __name__ == '__main__':
    render()
