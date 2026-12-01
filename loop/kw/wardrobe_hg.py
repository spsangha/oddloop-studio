"""Human Generator ready-to-wear loader for the kit (test/clothfit; method D = snugfit_kw.py, our own code).

OFF by default.  Only with KW_SNUG=1 does anything here run; with the switch off heads_hg / kwrun never import it.

  wear(p, outfit, G=None, slot=None)   swap a grafted HG person's cast clothes for a ready-to-wear outfit from the
                                       private kw-assets branch (humgen/ready/<slot>__<outfit>.{blend,json}), with its
                                       KW_Snug rest key, cuff key, body masks, kw_snug_hide mask and materials/textures.
  frame(kr)                            called by kwrun after each pose: for every worn outfit, a HELD pose (same pose as
                                       the frame before, or the first frame / a still) gets its own corrective key
                                       KW_Snug_held from snugfit_kw.pose_delta (cached per pose); moving frames use 0.
  clip_check(actor, garment, frame_start, frame_end, kr=None)
                                       scrub a Short's frame range and print ONE line: CLIPCHECK PASS|FAIL ...
                                       (visible cloth inside skin and visible skin through cloth, both <= 1 mm).

Episode use: role dict(outfit='Kimono') on an HG actor, or KW_OUTFIT='Maya=Kimono,Ben=Casual_Weekday'.
Nothing from Human Generator lives in this repo: garments, materials and textures come from kw-assets (KW_HG_READY).
"""
import os, json, time, re
import numpy as np
import bpy
from mathutils import Matrix

ON = os.environ.get('KW_SNUG') == '1'
LIB = os.environ.get('KW_HG_LIB', '/tmp/kw-assets/humgen/cast')
READY = os.environ.get('KW_HG_READY') or os.path.join(os.path.dirname(LIB), 'ready')
TOL_MM = 1.0
OPEN_R = float(os.environ.get('KW_SNUG_OPEN_R', '0.12'))   # hidden skin this close to an opening is re-tested per pose
RE_NDIR = int(os.environ.get('KW_SNUG_RE_NDIR', '96'))   # rays per vert for that re-test
LAYER = os.environ.get('KW_SNUG_LAYER', '1') != '0'   # cloth-against-cloth pass (only with KW_SNUG=1)
WORN = []          # [dict(p, G, garments, cov, flip, visible, fix, cache, last)]


def log(*a): print('wardrobe_hg', *a, flush=True)


def outfit_for(name, role):
    """the outfit asked for this actor: role['outfit'] or KW_OUTFIT='Name=Outfit,...' (None = keep the cast clothes)"""
    if role and role.get('outfit'): return role['outfit']
    for it in os.environ.get('KW_OUTFIT', '').split(','):
        if '=' in it and it.split('=')[0].strip() == name: return it.split('=', 1)[1].strip()
    return None


def _base(n): return re.sub(r'\.\d{3}$', '', n or '')


def _materials(names):
    """materials by name from the ready library (humgen/ready/materials.blend, images under ready/tex/)"""
    f = os.path.join(READY, 'materials.blend')
    if not names or not os.path.isfile(f): return {}
    have = {n: bpy.data.materials[n] for n in names if n in bpy.data.materials and bpy.data.materials[n].get('kw_ready')}
    want = [n for n in names if n not in have]
    if want:
        with bpy.data.libraries.load(f, link=False) as (s, d): d.materials = [n for n in s.materials if n in want]
        for m in d.materials:
            if m is None: continue
            m['kw_ready'] = 1; have[m.name] = m
            if m.node_tree:   # images were saved relative to the library: ready/tex/<name>.jpg
                for nd in m.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE' and nd.image and not os.path.isfile(bpy.path.abspath(nd.image.filepath)):
                        nd.image.filepath = os.path.join(READY, 'tex', os.path.basename(nd.image.filepath))
    return have


def wear(p, outfit, G=None, slot=None):
    if not ON or not outfit: return None
    import snugfit_kw as SF
    t0 = time.time(); G = G or getattr(p, 'hg', None); rig, body = G.rig, G.body
    slot = slot or getattr(G, 'slot', None)
    if not slot: log('no slot for', p.name); return None
    jf = os.path.join(READY, f'{slot}__{outfit}.json')
    if not os.path.isfile(jf): log('no ready outfit', slot, outfit, '- keeping the cast clothes'); return None
    meta = json.load(open(jf))
    cloth = [o for o in G.meshes if o is not body and 'cloth' in o.keys()]
    castmats = {_base(m.name): m for o in cloth for m in o.data.materials if m}
    coll = cloth[0].users_collection[0] if cloth and cloth[0].users_collection else body.users_collection[0]
    pinv = cloth[0].matrix_parent_inverse.copy() if cloth else Matrix.Identity(4)
    for o in cloth:
        if o in G.meshes: G.meshes.remove(o)
        if o in p.parts: p.parts.remove(o)
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(os.path.join(READY, f'{slot}__{outfit}.blend'), link=False) as (s, d):
        d.objects = [n for n in s.objects if n in meta['garments']]
    gs = [o for o in d.objects if o]
    if outfit != 'cast': castmats = {}    # pack outfits wear the pack's own materials (ready/materials.blend), the cast keeps its own
    want = {_base(n) for g in gs for n in meta.get('materials', {}).get(g.name, [])} - set(castmats)
    sex = 'female' if slot.startswith('f_') else 'male'
    mats = _materials(sorted({f'{sex}/{outfit}|{n}' for n in want} | want))     # the outfit's own colours first, else the base material
    for g in gs:
        coll.objects.link(g); g.parent = rig; g.matrix_parent_inverse = pinv; g['cloth'] = 1
        for m in g.modifiers:
            if m.type == 'ARMATURE': m.object = rig
        names = meta.get('materials', {}).get(g.name, [])
        g.data.materials.clear()
        for mn in names: g.data.materials.append(castmats.get(_base(mn)) or mats.get(f'{sex}/{outfit}|{_base(mn)}') or mats.get(_base(mn)))
        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else {}
        for kn in ('KW_Snug', 'KW_Cuff', 'KW_Layer'):
            if kn in kb: kb[kn].value = 1.0
    for m in body.modifiers:        # the outfit's own body masks
        if m.type == 'MASK' and (m.vertex_group or '').startswith('mask_'): m.show_render = m.show_viewport = m.vertex_group in meta['body_masks']
    for vg in meta['body_masks']:
        if vg.startswith('mask_') and not any(m.type == 'MASK' and m.vertex_group == vg for m in body.modifiers) and body.vertex_groups.get(vg):
            m = body.modifiers.new(vg, 'MASK'); m.vertex_group = vg; m.invert_vertex_group = True
    for m in [m for m in body.modifiers if m.name.startswith('kw_hide')]: body.modifiers.remove(m)   # cast tee's under-mask
    if body.vertex_groups.get('kw_hide'): body.vertex_groups.remove(body.vertex_groups['kw_hide'])
    G.meshes.extend(gs); p.parts.extend(gs)
    G.keys = [o.data.shape_keys.key_blocks for o in G.meshes if o.data.shape_keys]
    import heads_hg as H
    # ready garments were saved from a kit build and already carry its layer / collar offsets, cuff mask and cuff weights:
    # run the under-mask for the body only, never the garment offsets a second time (a 2nd collar offset after the
    # Solidify jagged the lab coat collar edge; the cuff weight move is not repeatable)
    pre = {g.name: {m.name for m in g.modifiers} for g in gs}; again = os.environ.get('KW_SNUG_REOFFSET') != '1' and any(n.startswith('kw_layer') for x in pre.values() for n in x)
    cf_ = H._cuff_fix
    if again: H._cuff_fix = lambda *a, **k: None
    try: H._hide_under(p, G)
    except Exception as e: log('hide_under skipped', repr(e))
    finally: H._cuff_fix = cf_
    if again:
        for g in gs:
            for m in [m for m in g.modifiers if m.name not in pre[g.name]]: g.modifiers.remove(m)
    vis = SF.visible_mask(body)
    hid = np.zeros(len(body.data.vertices), bool); hid[meta.get('kw_snug_hide', [])] = True
    vg = body.vertex_groups.get('kw_snug_hide') or body.vertex_groups.new(name='kw_snug_hide')
    vg.add([int(i) for i in np.where(hid)[0]], 1.0, 'REPLACE')
    m = body.modifiers.get('kw_snug_hide') or body.modifiers.new('kw_snug_hide', 'MASK'); m.vertex_group = 'kw_snug_hide'; m.invert_vertex_group = True
    cov = {}; old = rig.data.pose_position; rig.data.pose_position = 'REST'; SF.upd()
    bco, bP = SF.evaluated(body); bt = SF.bvh(bco, bP)
    for g in gs:
        cco, cP = SF.evaluated(g); fl = SF.winding(cco, cP, bt); cov[g.name] = (SF.covered(bco, bP, cco, cP, fl), fl); g['kw_flip'] = fl
    order = list(gs); lst = {}
    if len(gs) > 1: order = SF.layer_order(gs, body)     # inside-out (also measured by clip_check when the pass is off)
    lpose = {k: bool(v) for k, v in meta.get('layer', {}).items()}    # per pose class: layer pass on/off (the better one measured)
    if LAYER and len(gs) > 1 and any(lpose.get(k, True) for k in POSES):   # garment over garment: each pushed out over the ones beneath (rest key KW_Layer)
        _, lst = SF.layer_pass(gs, order)
    rig.data.pose_position = old; SF.upd()
    # hidden skin near a garment opening (sleeve, hem, collar) may come into view in a pose (arm raised: looking up
    # the sleeve) -> re-tested per held pose in frame(); measured at rest, within OPEN_R of an open edge
    rig.data.pose_position = 'REST'; SF.upd(); bco, _ = SF.evaluated(body); pts = []
    for g in gs:
        cco, _ = SF.evaluated(g); cnt = {}
        for pl in g.data.polygons:
            for k_ in pl.edge_keys: cnt[k_] = cnt.get(k_, 0) + 1
        pts += [cco[v] for v in sorted({v for k_, c_ in cnt.items() if c_ == 1 for v in k_})]
    rig.data.pose_position = old; SF.upd()
    cand = []
    if pts:
        from mathutils.kdtree import KDTree
        from mathutils import Vector
        kd = KDTree(len(pts)); [kd.insert(Vector(x), j) for j, x in enumerate(pts)]; kd.balance()
        cand = [int(i) for i in np.where(hid)[0] if kd.find(Vector(bco[i]))[2] < OPEN_R]
    fix = meta.get('fix', {})
    W = dict(p=p, G=G, garments=gs, cov=cov, vis0=vis, hid0=hid, cand=cand, hid=hid, visible=vis & ~hid, gap=fix.get('gap', SF.GAP), iso=fix.get('iso', SF.ISO), pull=fix.get('pull', SF.PULL), cache={}, last=None, outfit=outfit, order=order,
             lpose=lpose, cleared={'stand': meta.get('standing_ok', True), 'raise': meta.get('standing_ok', True), 'sit': meta.get('seated_ok', True)}, warned=set())
    WORN.append(W); G.snug = W
    log(p.name, slot, outfit, 'worn:', [g.name for g in gs], 'materials', sum(1 for g in gs for x in g.data.materials if x),
        'hidden skin', int(hid.sum()), 'layers', [g.name for g in order] if len(order) > 1 else '-', lst, 's', round(time.time() - t0, 1))
    return gs


def _sig(rig):
    a = [np.array(rig.matrix_world)]
    for pb in rig.pose.bones:
        if pb.bone.use_deform: a.append(np.array(pb.matrix))
    return np.round(np.concatenate([x.ravel() for x in a]), 4)


def _set_held(W, delta):
    import snugfit_kw as SF
    for g in W['garments']:
        d = delta.get(g.name) if delta else None
        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else None
        if d is None:
            if kb and 'KW_Snug_held' in kb: kb['KW_Snug_held'].value = 0.0
            continue
        SF._key(g, 'KW_Snug_held', d, 1.0)


def _set_lhide(W, lh):
    import snugfit_kw as SF
    if len(W.get('order', [])) < 2: return
    for g in W['garments']:
        m = lh.get(g.name) if lh else None
        if m is None and not g.modifiers.get('kw_layer_hide'): continue
        SF.set_hide(g, m)


def _set_hid(W, hid):
    if W.get('hid') is not None and np.array_equal(W['hid'], hid): return
    body = W['G'].body; vg = body.vertex_groups['kw_snug_hide']
    vg.remove(list(range(len(body.data.vertices)))); vg.add([int(i) for i in np.where(hid)[0]], 1.0, 'REPLACE'); W['hid'] = hid.copy()


POSES = ('rest', 'stand', 'sit', 'raise')


def pose_class(rig):
    """rest | sit (thighs bent forward over 45 degrees) | raise (an upper arm above horizontal) | stand"""
    from mathutils import Vector
    if rig.data.pose_position == 'REST' or all(pb.matrix_basis.is_identity for pb in rig.pose.bones): return 'rest'
    M = rig.matrix_world.to_3x3(); up = (M @ Vector((0, 0, 1))).normalized()

    def d(n):
        pb = rig.pose.bones.get(n)
        return None if pb is None else (M @ (pb.tail - pb.head)).normalized()
    th = [x for x in (d('thigh.L'), d('thigh.R')) if x is not None]
    if th and sum(-x.dot(up) for x in th) / len(th) < 0.7071: return 'sit'
    if any(x is not None and x.dot(up) > 0.0 for x in (d('upper_arm.L'), d('upper_arm.R'))): return 'raise'
    return 'stand'


def _set_layer(W, on):
    """rest layer key KW_Layer on/off for this pose (the outfit json says which is better per pose class)"""
    for g in W['garments']:
        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else {}
        if 'KW_Layer' in kb: kb['KW_Layer'].value = 1.0 if on else 0.0


def frame(kr=None):
    """after the pose of the current frame: held pose -> its corrective key (cached), moving -> key 0"""
    if not ON or not WORN: return
    import snugfit_kw as SF
    SF.upd()
    for W in list(WORN):
        try: W['G'].rig.name
        except ReferenceError: WORN.remove(W); continue     # actor deleted (a new scene build)
        sg = _sig(W['G'].rig); held = W['last'] is None or (len(sg) == len(W['last']) and np.abs(sg - W['last']).max() < 1e-4)
        W['last'] = sg
        if not held: _set_held(W, None); _set_lhide(W, None); _set_layer(W, LAYER); continue
        key = sg.tobytes(); pc = pose_class(W['G'].rig); lay = LAYER and len(W['order']) > 1 and W['lpose'].get(pc, True)
        if not W['cleared'].get(pc, True) and pc not in W['warned']:
            W['warned'].add(pc); log('WARNING', W['p'].name, W['outfit'], 'is not cleared for', 'seated' if pc == 'sit' else 'standing',
                                     'poses (clip_check failed there in the wardrobe test): frame the shot to avoid it or pick another outfit')
        _set_layer(W, lay)
        if key not in W['cache']:
            t0 = time.time(); _set_held(W, None); _set_lhide(W, None); SF.upd(); d = {}; iso0 = SF.ISO; SF.ISO = W['iso']   # the outfit's own tuning
            hid = W['hid0'].copy(); nexp = 0
            if W['cand']:     # hidden skin that this pose brings into view from some side: show it again
                _set_hid(W, W['hid0'])
                ok = SF.hide_occluded(W['G'].body, W['garments'], [], cand=W['cand'], ndir=RE_NDIR, cone=1.5, hem=0)   # dense, near-hemisphere: grazing views up a sleeve
                exp = [i for i in W['cand'] if not ok[i]]; hid[exp] = False; nexp = len(exp)
            _set_hid(W, hid); W['visible'] = W['vis0'] & ~hid
            for g in W['garments']:
                c, fl = W['cov'][g.name]
                k, tot, _, npull = SF.pose_delta(W['G'].body, g, c, fl, 'KW_Snug_held', gap=W['gap'], visible=W['visible'], pull=W['pull'])
                if k is not None: d[g.name] = tot.copy(); k.value = 0.0
            SF.ISO = iso0
            if lay:     # then each garment out over the ones beneath it, in this pose
                _set_held(W, d); SF.upd(); d, _ = SF.layer_pass(W['garments'], W['order'], name='KW_Snug_held', key_delta=d)
                _set_held(W, d); SF.upd(); lh = SF.layer_hide(W['order'])      # what still shows through: hide it (outer cloth right under it)
                W['lhide'] = lh
            else: W['lhide'] = None
            lh = W.pop('lhide', None)
            W['cache'][key] = (d, hid, lh); log(W['p'].name, 'held pose corrected', len(d), 'garments, skin shown again', nexp,
                                                 'cloth hidden under a cover', {k: int(v.sum()) for k, v in lh.items() if v.any()} if lh else {}, 's', round(time.time() - t0, 1))
        d, hid, lh = W['cache'][key]; _set_hid(W, hid); W['visible'] = W['vis0'] & ~hid
        _set_held(W, d); _set_lhide(W, lh)
    SF.upd()


def clip_check(actor, garment=None, frame_start=1, frame_end=1, kr=None, fps=None, step=1):
    """one PASS/FAIL line for this actor (all its worn garments, or the one named) over the frame range"""
    import snugfit_kw as SF
    p = getattr(actor, 'p', actor); W = getattr(getattr(p, 'hg', None), 'snug', None)
    if W is None: print(f'CLIPCHECK {getattr(p, "name", p)} SKIP no snug outfit'); return None
    gs = [g for g in W['garments'] if garment is None or (garment if isinstance(garment, str) else garment.name).upper() in g.name.upper()]
    sc = bpy.context.scene; f0 = sc.frame_current; fps = fps or sc.render.fps
    worst = (0.0, None, None); poke = (0.0, None, None); lay = (0.0, None, None); raw = 0.0   # judged outside the contact zones (skin on skin), as the test rule
    for f in range(frame_start, frame_end + 1, step):
        if kr is not None: kr.update(f / fps)
        else: sc.frame_set(f)
        frame(kr)
        for g in gs:
            c, fl = W['cov'][g.name]; r = SF.measure(W['G'].body, g, c, fl, W['visible'])
            raw = max(raw, r['worst_vis_mm'])
            if r.get('worst_vis_free_mm', 0.0) > worst[0]: worst = (r['worst_vis_free_mm'], f, g.name)
            if r.get('poke_vis_free_mm', 0.0) > poke[0]: poke = (r['poke_vis_free_mm'], f, g.name)
        if len(W['order']) > 1 and garment is None:   # cloth against cloth, visible parts only (pass on or off)
            for gn, r in SF.measure_layers(W['order']).items():
                v = max(r['in_mm'], r['through_mm'])
                if v > lay[0]: lay = (v, f, f"{r['through_of'] if r['through_mm'] >= r['in_mm'] else r['in_of']} vs {gn}")
    if kr is None: sc.frame_set(f0)
    ok = worst[0] <= TOL_MM and poke[0] <= TOL_MM and lay[0] <= TOL_MM
    print(f'CLIPCHECK {"PASS" if ok else "FAIL"} {p.name} {W["outfit"]} f{frame_start}-{frame_end}: cloth in skin {worst[0]:.1f} mm'
          f'{" @f%s %s" % (worst[1], worst[2]) if worst[1] else ""}, skin through cloth {poke[0]:.1f} mm{" @f%s %s" % (poke[1], poke[2]) if poke[1] else ""} (incl. contact zones {raw:.1f} mm), cloth through cloth {lay[0]:.1f} mm{" @f%s %s" % (lay[1], lay[2]) if lay[1] else ""}', flush=True)
    return ok
