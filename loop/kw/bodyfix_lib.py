"""Shared load-time body fixes for the HG test scripts (test branch only). Acts on the in-memory copy; never saves.

Diagnosis (run 1): the HG body has only 'Male' + 'LIVE_KEY_PERMANENT' (HG bakes every body slider into that one key);
the clothes follow it through their own 'Body Proportions' key. So the build is reduced with a new region-limited key
(kw_avg = -AVG x the LIVE delta on the torso / upper arms), transferred to the clothes by nearest body vertex.
"""
import math, bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import heads_hg as HGH
log = lambda *a: print('Saved-' + ' '.join(str(x) for x in a), flush=True)

AVG = 0.35            # share of the HG build delta removed on the torso / upper arms (toward the HG base male)
WRAP = dict(offset=0.006, start=0.008, ramp=0.02, wmax=0.85)       # tee shrinkwrap: stand-off above 'start' is pulled in
LEATHER = (0.075, 0.05, 0.038); LEATHER_MIX = 0.5
# relaxed hand (deg flexion per joint, index..pinky; MCP, PIP, DIP): resting-hand cascade, more curl toward the pinky
RELAX = {2: (20, 30, 12), 3: (25, 38, 15), 4: (30, 42, 18), 5: (35, 42, 18)}
THUMB = ((20, 0, 18), (15, 0, 0), (12, 0, 0))    # (x, y, z*side): thumb rotated in toward the index
TOE_OUT = 8.0                                   # deg per foot, relaxed stance


def driven(o):
    ad = o.data.shape_keys.animation_data if o.data.shape_keys else None
    return {d.data_path.split('"')[1] for d in ad.drivers if '"' in d.data_path} if ad else set()


def diag(G):
    for o in G.meshes:
        kb = o.data.shape_keys.key_blocks if o.data.shape_keys else []
        dv = driven(o)
        keys = [(k.name, round(k.value, 2)) for k in kb if k.name != 'Basis' and k.name not in dv and abs(k.value) > 0.01]
        log('diag', o.name, 'mods', [(m.type, m.name) for m in o.modifiers], 'keys', keys[:20], 'driven', sorted(dv)[:12])


def masks(G, on):
    for m in G.body.modifiers:
        if m.type == 'MASK': m.show_viewport = on


def _region_w(G, P):
    """weight of the build reduction: torso + upper arms (hips .. neck base), off on head, forearms/hands, legs"""
    rw = G.rest_world
    hz = 0.5 * (rw['thigh.L'][0].z + rw['thigh.R'][0].z); sz = max(rw['upper_arm.L'][0].z, rw['upper_arm.R'][0].z)
    cx = 0.5 * (rw['upper_arm.L'][0].x + rw['upper_arm.R'][0].x)
    ex = max(abs(rw['forearm.L'][0].x - cx), abs(rw['forearm.R'][0].x - cx))
    z = P[:, 2]; ax = np.abs(P[:, 0] - cx)
    w = np.clip((z - (hz - 0.03)) / 0.08, 0, 1) * np.clip(((sz + 0.08) - z) / 0.06, 0, 1)
    w *= np.clip((ex - ax) / 0.05, 0, 1)      # fade out before the elbows
    return w


def fix_build(p, G):
    # 1. build toward average: kw_avg on body + clothes
    body = G.body; kb = body.data.shape_keys.key_blocks
    live = kb.get('LIVE_KEY_PERMANENT')
    if live is not None:
        n = len(body.data.vertices); a = np.empty(n * 3); b = np.empty(n * 3)
        live.data.foreach_get('co', a); live.relative_key.data.foreach_get('co', b)
        dl = (a - b).reshape(-1, 3) * live.value
        Pw = HGH._mix_world(body); w = _region_w(G, Pw)
        dl_local = -AVG * dl * w[:, None]
        nk = body.shape_key_add(name='kw_avg', from_mix=False); base = np.empty(n * 3); kb[0].data.foreach_get('co', base)
        nk.data.foreach_set('co', (base.reshape(-1, 3) + dl_local).ravel()); nk.value = 1.0
        M3 = np.array(body.matrix_world.to_3x3()); dw = dl_local @ M3.T
        kd = KDTree(n); [kd.insert(Pw[i], i) for i in range(n)]; kd.balance()
        for o in G.meshes:
            if o is body or o.name.startswith(('HG_Eyes', 'HG_Teeth')): continue
            cw = HGH._mix_world(o); m_ = len(cw); d = np.zeros((m_, 3))
            for i in range(m_): d[i] = dw[kd.find(cw[i])[1]]
            if not np.any(np.abs(d) > 1e-5): continue
            if o.data.shape_keys is None: o.shape_key_add(name='Basis', from_mix=False)
            Mi3 = np.array(o.matrix_world.to_3x3().inverted()); ok = o.shape_key_add(name='kw_avg', from_mix=False)
            bb = np.empty(m_ * 3); o.data.shape_keys.key_blocks[0].data.foreach_get('co', bb)
            ok.data.foreach_set('co', (bb.reshape(-1, 3) + d @ Mi3.T).ravel()); ok.value = 1.0
        log('fix build kw_avg', f'-{AVG:.2f} x LIVE delta on torso/upper arms; max shift mm', round(1000 * float(np.abs(dw).max()), 1),
            'verts', int((w > 0).sum()))
    bpy.context.view_layer.update()
    # 2. tee lies on the body in POSE too: shrinkwrap (outside, 6 mm) weighted by the rest stand-off; cuffs/hem/neck kept
    tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
    if tee is not None and WRAP:
        bw = HGH._mix_world(body); tw = HGH._mix_world(tee)
        bt = BVHTree.FromPolygons([V(x) for x in bw], [list(pl.vertices) for pl in body.data.polygons])
        ec = {}
        for pl in tee.data.polygons:
            vs = list(pl.vertices)
            for a_, b_ in zip(vs, vs[1:] + vs[:1]): e = (min(a_, b_), max(a_, b_)); ec[e] = ec.get(e, 0) + 1
        bnd = sorted({v for e, c_ in ec.items() if c_ == 1 for v in e})
        kb_ = KDTree(max(1, len(bnd))); [kb_.insert(V(tw[v]), i) for i, v in enumerate(bnd)]; kb_.balance()
        vg = tee.vertex_groups.get('kw_bf_wrap') or tee.vertex_groups.new(name='kw_bf_wrap'); nw = 0; ds = []
        for i, c in enumerate(tw):
            q = bt.find_nearest(V(c))
            if q[0] is None: continue
            d = q[3]; ds.append(d)
            w = min(WRAP['wmax'], max(0.0, (d - WRAP['start']) / WRAP['ramp']))
            if bnd: w *= min(1.0, max(0.0, (kb_.find(V(c))[2] - 0.02) / 0.04))
            if w > 0: vg.add([i], w, 'REPLACE'); nw += 1
        m = tee.modifiers.new('kw_bf_wrap', 'SHRINKWRAP'); m.target = body; m.wrap_method = 'NEAREST_SURFACEPOINT'
        m.wrap_mode = 'OUTSIDE_SURFACE'; m.offset = WRAP['offset']; m.vertex_group = vg.name
        idx = next((j for j, mm in enumerate(tee.modifiers) if mm.type in ('SUBSURF', 'MULTIRES', 'SOLIDIFY')), None)
        if idx is not None:
            try: tee.modifiers.move(len(tee.modifiers) - 1, idx)
            except Exception as e: log('fix wrap move failed', repr(e))
        log('fix tee wrap', tee.name, 'verts weighted', nw, 'rest standoff median/p95 mm', round(1000 * float(np.median(ds)), 1),
            round(1000 * float(np.percentile(ds, 95)), 1), 'mods', [mm.type for mm in tee.modifiers])
    # 3. shoes: base colour toward plain dark leather (normal/roughness maps kept)
    for o in G.meshes:
        if not any(k in o.name.upper() for k in ('SHOE', 'SNEAKER')): continue
        for mt in o.data.materials:
            if not (mt and mt.use_nodes): continue
            N, L = mt.node_tree.nodes, mt.node_tree.links
            bs = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
            if bs is None or 'kw_bf_leather' in N: continue
            mx = N.new('ShaderNodeMix'); mx.name = 'kw_bf_leather'; mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = LEATHER_MIX
            mx.inputs['B'].default_value = (*LEATHER, 1)
            if bs.inputs['Base Color'].links: L.new(bs.inputs['Base Color'].links[0].from_socket, mx.inputs['A'])
            else: mx.inputs['A'].default_value = bs.inputs['Base Color'].default_value
            L.new(mx.outputs['Result'], bs.inputs['Base Color'])
            log('fix shoe mat', mt.name, 'mix', LEATHER_MIX)
