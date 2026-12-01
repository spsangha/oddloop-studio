"""snugfit_kw: our own cloth-vs-body fit (written from the public method description of SnugFit, no code copied).

    import snugfit_kw as SF
    SF.snug(body, garment)                       # rest pass: shape key KW_Snug (cloth verts out to GAP, push diffused, two-way)
    SF.pose_pass(body, garment, frames)          # pose pass: corrective key KW_Snug_f<frame> per held pose, keyed by frame
    SF.clip_check(body, garment, f0, f1)         # -> dict(worst_mm, frame, inside) over the frame range

Rest pass
- cloth verts inside the body or closer than GAP (2 mm) get a push out along the body normal to GAP;
- the push is diffused over the cloth edge graph (DECAY per ring, ~2-3 cm reach), pushed verts kept at least at GAP, so a
  fold near the body moves out as a whole instead of being ironed flat;
- two-way: covered body verts that stand outside the cloth (body detail between cloth verts) push the nearest cloth
  face's verts out past them by GAP, then the diffusion runs again.
Pose pass (what SnugFit does not do): the same push computed on the posed (evaluated) meshes at each held pose, turned
back into rest space with the per-vertex 3x3 Jacobian of the modifier stack (3 finite-difference evaluations, so it
works with armature, corrective keys, dual quaternion, anything linear-ish), stored as a shape key keyed to 1 on that
frame and 0 elsewhere. A key is plain data: it renders on any machine, no Python at render time.
"""
import time, math
import numpy as np
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import os as _os
GAP = float(_os.environ.get('KW_SNUG_GAP', '0.002'))   # target clearance cloth -> skin (m)
ISO = int(_os.environ.get('KW_SNUG_ISO', '0'))         # deep (> MAXPUSH) clusters of at most ISO verts are still pushed (smoothed)
NEAR = 0.04          # only body surface within 4 cm counts as "the body under this cloth vert"
DECAY = 0.82         # diffusion: share of the push kept per edge ring
ITERS = 40
MAXPUSH = 0.012      # deeper than this is an LBS pinch (armpit/elbow), left to the corrective smooth, never shoved out as a flap
COVER = 0.03         # a body vert is "covered" by a garment if its outward ray meets the garment within 3 cm (rest)
TOPO = ('SUBSURF', 'SOLIDIFY', 'MASK', 'MULTIRES', 'REMESH', 'DECIMATE', 'PARTICLE_SYSTEM')


def upd(): bpy.context.view_layer.update()


def evaluated(o, keep_mask=False):
    """world verts + polygons of o after deform modifiers only (topology modifiers off, so vert i = mesh vert i)"""
    off = [m for m in o.modifiers if m.type in TOPO and m.show_viewport and not (keep_mask and m.type == 'MASK')]
    for m in off: m.show_viewport = False
    upd(); dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co)
    W = np.array(oe.matrix_world); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    P = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    for m in off: m.show_viewport = True
    if n != len(o.data.vertices): raise RuntimeError(f'{o.name}: evaluated {n} verts != {len(o.data.vertices)}')
    return co, P


def bvh(co, P): return BVHTree.FromPolygons([V(x) for x in co], P)


def edges(o):
    e = np.array([tuple(k) for k in o.data.edge_keys], dtype=np.int64).reshape(-1, 2); return e


def signed(pts, tree, near=NEAR, flip=1.0):
    """signed distance of pts to the surface (>0 outside along the face normal), nearest point, normal; nan if far"""
    global LAST_FI
    n = len(pts); s = np.full(n, np.nan); q = np.zeros((n, 3)); nr = np.zeros((n, 3)); LAST_FI = np.full(n, -1, np.int64)
    for i, p in enumerate(pts):
        loc, no, fi, d = tree.find_nearest(V(p), near)
        if loc is None: continue
        no = no * flip; q[i] = loc; nr[i] = no; s[i] = (V(p) - loc).dot(no); LAST_FI[i] = fi
    return s, q, nr


def face_vis(P, vis):
    """polygon visible <=> all its verts survive the body's mask modifiers"""
    return np.array([bool(vis[list(pl)].all()) for pl in P]) if vis is not None else None


def winding(cloth_co, cloth_P, body_tree):
    """+1 if the cloth faces point away from the body (most cloth), -1 if the garment is wound inward"""
    t = bvh(cloth_co, cloth_P); sg = []
    for x in cloth_co[::max(1, len(cloth_co) // 300)]:
        bq = body_tree.find_nearest(V(x), NEAR)
        if bq[0] is None: continue
        cq = t.find_nearest(V(x))
        sg.append(np.sign(cq[1].dot(V(x) - bq[0])))
    return -1.0 if sg and np.mean(sg) < 0 else 1.0


def covered(body_co, body_P, cloth_co, cloth_P, flip=1.0, idx=None):
    """body verts whose outward normal ray meets the cloth within COVER (rest pose)"""
    bn = vnormals(body_co, body_P); t = bvh(cloth_co, cloth_P); out = []
    for i in (range(len(body_co)) if idx is None else idx):
        h = t.ray_cast(V(body_co[i]) + V(bn[i]) * 1e-4, V(bn[i]), COVER)
        if h[0] is not None: out.append(i)
    return np.array(out, dtype=np.int64)


def vnormals(co, P):
    n = np.zeros_like(co)
    for pl in P:
        a = co[pl[0]]
        for k in range(1, len(pl) - 1):
            c = np.cross(co[pl[k]] - a, co[pl[k + 1]] - a); n[pl[0]] += c; n[pl[k]] += c; n[pl[k + 1]] += c
    l = np.linalg.norm(n, axis=1, keepdims=True); l[l == 0] = 1; return n / l


def push_field(cloth_co, cloth_P, E, body_co, body_P, cov, flip, gap=GAP, rounds=2, fvis=None):
    """world-space displacement for every cloth vert (rest or posed meshes).
    The push is a scalar that fades over the edge graph; every vert moves along its OWN outward direction (body normal under
    it, else its cloth normal), so a push on one side of a sleeve never drags the far side of the sleeve into the arm."""
    bt = bvh(body_co, body_P); n = len(cloth_co)
    s, q, nr = signed(cloth_co, bt); fi0 = LAST_FI.copy()
    if fvis is not None: s = np.where((fi0 >= 0) & fvis[np.maximum(fi0, 0)], s, np.nan)   # only skin the camera can see
    _, _, nr2 = signed(cloth_co, bt, near=3 * NEAR)
    cn = vnormals(cloth_co, cloth_P) * flip
    has = np.linalg.norm(nr2, axis=1) > 0.5
    dirn = np.where(has[:, None], nr2, cn)
    need = np.zeros(n)
    m = ~np.isnan(s) & (s < gap)
    need[m] = gap - s[m]
    deep = need > MAXPUSH
    if ISO and deep.any():
        # isolated deep spots (a few verts, not an LBS pinch band) are pushed anyway; the edge fade smooths the bump
        par = np.arange(n)
        def fnd(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for a_, b_ in E[deep[E[:, 0]] & deep[E[:, 1]]]:
            ra, rb = fnd(a_), fnd(b_)
            if ra != rb: par[ra] = rb
        di = np.where(deep)[0]; roots = np.array([fnd(i) for i in di]); u, c = np.unique(roots, return_counts=True)
        small = set(u[c <= ISO].tolist())
        keep = np.array([r_ in small for r_ in roots])
        need[di[keep]] = np.minimum(need[di[keep]], 0.04); need[di[~keep]] = 0.0
    else:
        need[deep] = 0.0
    deg = np.zeros(n); np.add.at(deg, E[:, 0], 1); np.add.at(deg, E[:, 1], 1); deg[deg == 0] = 1
    a = np.zeros(n)
    for r in range(rounds):
        con = need > 0
        a = np.maximum(a, need)
        for _ in range(ITERS):
            acc = np.zeros(n); np.add.at(acc, E[:, 0], a[E[:, 1]]); np.add.at(acc, E[:, 1], a[E[:, 0]])
            a = np.maximum(a, DECAY * acc / deg)
        D = dirn * a[:, None]
        if r == rounds - 1 or cov is None or not len(cov): break
        # two-way: covered body verts outside the moved cloth -> the nearest cloth face's verts go out past them
        moved = cloth_co + D; ct = bvh(moved, cloth_P); add = 0
        if r == 0: bn = vnormals(body_co, body_P)
        for bi in cov:
            # body vert outside the cloth <=> a ray from it back into the body crosses the cloth (verts past a hem don't)
            p = V(body_co[bi]); loc, no, fi, d = ct.ray_cast(p + V(bn[bi]) * gap, V(-bn[bi]), 0.03)
            if loc is None or (no * flip).dot(V(bn[bi])) <= 0: continue
            e = d - gap
            if e > -gap * 0.5:
                for vi in cloth_P[fi]:
                    need[vi] = max(need[vi], a[vi] + e + gap); add += 1
        if not add: break
    return D, int(m.sum())


def _key(o, name, delta_local, value=1.0):
    if o.data.shape_keys is None: o.shape_key_add(name='Basis', from_mix=False)
    kb = o.data.shape_keys.key_blocks; k = kb.get(name) or o.shape_key_add(name=name, from_mix=False)
    base = np.empty(3 * len(o.data.vertices)); kb[0].data.foreach_get('co', base)
    k.data.foreach_set('co', base + delta_local.reshape(-1)); k.value = value; k.relative_key = kb[0]
    return k


def snug(body, garment, cov=None, gap=GAP, name='KW_Snug'):
    """rest pass (armature in REST). Returns stats; leaves shape key `name` at 1"""
    t0 = time.time(); rigs = _rigs(body, garment); old = [r.data.pose_position for r in rigs]
    for r in rigs: r.data.pose_position = 'REST'
    k = garment.data.shape_keys.key_blocks.get(name) if garment.data.shape_keys else None
    if k: k.value = 0.0
    bco, bP = evaluated(body); cco, cP = evaluated(garment)
    fl = winding(cco, cP, bvh(bco, bP))
    if cov is None: cov = covered(bco, bP, cco, cP, fl)
    E = edges(garment)
    D, npush = push_field(cco, cP, E, bco, bP, cov, fl, gap)
    Mi = np.array(garment.matrix_world.inverted())[:3, :3]
    _key(garment, name, D @ Mi.T)
    for r, p in zip(rigs, old): r.data.pose_position = p
    return dict(pushed=npush, moved=int((np.linalg.norm(D, axis=1) > 1e-4).sum()), mean_mm=round(1000 * float(np.linalg.norm(D, axis=1).mean()), 2),
                max_mm=round(1000 * float(np.linalg.norm(D, axis=1).max()), 1), s=round(time.time() - t0, 1), flip=fl, cov=cov)


def add_smooth(garment, factor=0.5, iterations=10):
    """pose-time relax of the skinning: Corrective Smooth right after the Armature (smooths only the pose delta, so rest folds
    stay). Plain modifier data, works in any Short and any pose with no Python at render time."""
    m = garment.modifiers.get('KW_Relax') or garment.modifiers.new('KW_Relax', 'CORRECTIVE_SMOOTH')
    m.factor = factor; m.iterations = iterations; m.smooth_type = 'LENGTH_WEIGHTED'; m.rest_source = 'ORCO'; m.use_pin_boundary = True
    names = [x.name for x in garment.modifiers]; ai = next((i for i, x in enumerate(garment.modifiers) if x.type == 'ARMATURE'), -1)
    with bpy.context.temp_override(object=garment):
        while names.index('KW_Relax') > ai + 1:
            bpy.ops.object.modifier_move_up(modifier='KW_Relax'); names = [x.name for x in garment.modifiers]
    return m


HEM = 0.04             # covered skin further than this from every garment opening is never seen -> hidden

def hide_covered(body, garments, hem=HEM, group='kw_snug_hide'):
    """rest pose: body verts covered by a garment and > hem from any of its openings (boundary edges) are never visible;
    put them in vertex group `group` (a MASK modifier hides them at render). Returns the bool mask of hidden verts."""
    from mathutils.kdtree import KDTree
    rigs = _rigs(body, *garments); old = [r.data.pose_position for r in rigs]
    for r in rigs: r.data.pose_position = 'REST'
    bco, bP = evaluated(body); bt = bvh(bco, bP); hid = np.zeros(len(bco), bool)
    for g in garments:
        cco, cP = evaluated(g); fl = winding(cco, cP, bt); cov = covered(bco, bP, cco, cP, fl)
        E = edges(g); cnt = {}
        for pl in cP:
            for k in range(len(pl)):
                e = tuple(sorted((pl[k], pl[(k + 1) % len(pl)]))); cnt[e] = cnt.get(e, 0) + 1
        bnd = sorted({v for e, c in cnt.items() if c == 1 for v in e})
        kd = KDTree(max(1, len(bnd)))
        for j, v in enumerate(bnd): kd.insert(V(cco[v]), j)
        kd.balance()
        for i in cov:
            if not bnd or kd.find(V(bco[i]))[2] > hem: hid[i] = True
    for r, p in zip(rigs, old): r.data.pose_position = p
    vg = body.vertex_groups.get(group) or body.vertex_groups.new(name=group)
    vg.add([int(i) for i in np.where(hid)[0]], 1.0, 'REPLACE')
    m = body.modifiers.get(group) or body.modifiers.new(group, 'MASK')
    m.vertex_group = group; m.invert_vertex_group = True
    return hid


PULL = int(_os.environ.get('KW_SNUG_PULL', '6'))   # max visible pokes per pose for the local pull (0 = off)
HEM_KEEP = float(_os.environ.get('KW_SNUG_HEMKEEP', '0.02'))


def hide_occluded(body, garments, frames, already=None, cand_dist=0.03, ndir=24, cone=1.2, reach=0.6, hem=None, self_occ=True, cand=None):
    """skin that every outward ray (a cone of ndir directions, half-angle `cone` rad) meets a garment - or, with self_occ,
    another part of the body more than 1 cm away (an arm over the armpit) - in EVERY listed frame is hidden from every
    camera side -> hidden too. Candidates: visible skin within cand_dist of a garment at rest. Skin within `hem` of an
    open garment edge must pass a near-hemisphere test (cone 1.5 rad, 3x the rays): grazing views under a hem."""
    sc = bpy.context.scene; f0 = sc.frame_current; n = len(body.data.vertices)
    hem = HEM_KEEP if hem is None else hem; frames = list(frames) or [f0]
    ok = np.zeros(n, bool); near = np.zeros(n, bool); first = True
    rng = np.random.default_rng(7)
    def dirs(k):
        D = rng.normal(size=(k, 3)); return D / np.linalg.norm(D, axis=1, keepdims=True)
    D1 = dirs(ndir); D2 = dirs(ndir * 3)
    for f in frames:
        if f != sc.frame_current: sc.frame_set(f)
        bco, bP = evaluated(body); bn = vnormals(bco, bP)
        co = []; P = []
        for g in garments:
            c, p = evaluated(g); o = sum(len(x) for x in co); co.append(c); P += [tuple(i + o for i in pl) for pl in p]
        gt = bvh(np.concatenate(co), P); bt = bvh(bco, bP) if self_occ else None
        if first:
            if cand is None: cand = [i for i in range(n) if (already is None or not already[i]) and gt.find_nearest(V(bco[i]), cand_dist)[0] is not None]
            ok[cand] = True; first = False
            if hem > 0:
                bd = []
                for g in garments:
                    cnt = {}
                    for pl in g.data.polygons:
                        vs = list(pl.vertices)
                        for a, b in zip(vs, vs[1:] + vs[:1]): k = (min(a, b), max(a, b)); cnt[k] = cnt.get(k, 0) + 1
                    gi = sorted({v for k, c in cnt.items() if c == 1 for v in k}); gc, _ = evaluated(g)
                    bd += [gc[i] for i in gi]
                if bd:
                    from mathutils.kdtree import KDTree
                    kd = KDTree(len(bd))
                    for j, c in enumerate(bd): kd.insert(V(c), j)
                    kd.balance()
                    for i in np.where(ok)[0]: near[i] = kd.find(V(bco[i]))[2] < hem
        for i in np.where(ok)[0]:
            nv = bn[i]; p = V(bco[i] + nv * 0.001); cn = np.cos(1.5 if near[i] else cone)
            for d in (D2 if near[i] else D1):
                if np.dot(d, nv) < cn: d = d - np.dot(d, nv) * nv + nv * cn; d = d / np.linalg.norm(d)
                if gt.ray_cast(p, V(d), reach)[0] is not None: continue
                if bt is not None:
                    q = V(bco[i] + nv * 0.003 + d * 0.01); h = bt.ray_cast(q, V(d), reach)
                    if h[0] is not None: continue
                ok[i] = False; break
    if sc.frame_current != f0: sc.frame_set(f0)
    return ok


def trim_cuffs(garment, rig, margin=0.005, start=0.07, name='KW_Cuff'):
    """sleeves that run past the wrist: squeeze the last `start` m of sleeve so it ends `margin` before the wrist
    (rest pose, shape key `name`), and move the squeezed verts' hand/finger weights onto the forearm. Returns cm trimmed per side."""
    import re
    old = rig.data.pose_position; rig.data.pose_position = 'REST'
    k = garment.data.shape_keys.key_blocks.get(name) if garment.data.shape_keys else None
    if k: k.value = 0.0
    co, _ = evaluated(garment); Mi = np.array(garment.matrix_world.inverted())[:3, :3]; M = np.array(rig.matrix_world)
    out = {}; D = np.zeros_like(co)
    for side in ('L', 'R'):
        fb = rig.data.bones.get(f'forearm.{side}'); hb = rig.data.bones.get(f'hand.{side}')
        if not fb or not hb: continue
        W = M[:3, :3] @ np.array(hb.head_local) + M[:3, 3]; Fh = M[:3, :3] @ np.array(fb.head_local) + M[:3, 3]
        a = W - Fh; L = np.linalg.norm(a); a /= L
        t = (co - W) @ a; r = np.linalg.norm((co - W) - t[:, None] * a, axis=1)
        sel = (t > -start) & (t < 0.25) & (r < 0.09) & (t > -L)
        if not sel.any(): continue
        tm = t[sel].max()
        if tm <= -margin: out[side] = 0.0; continue
        t0 = -start; nt = t0 + (t - t0) * ((-margin - t0) / (tm - t0)); mv = sel & (t > t0)
        D[mv] += ((nt - t)[mv, None]) * a
        out[side] = round(100 * (tm + margin), 1)
        hg = [vg for vg in garment.vertex_groups if re.match(rf'^(hand|palm\.\d+|f_\w+|thumb\.\d+)(\.\d+)?\.{side}$', vg.name)]
        fg = garment.vertex_groups.get(f'forearm.{side}') or garment.vertex_groups.new(name=f'forearm.{side}')
        idx = [int(i) for i in np.where(mv)[0]]
        for vi in idx:
            v = garment.data.vertices[vi]; w = 0.0
            for gg in v.groups:
                if any(gg.group == h.index for h in hg): w += gg.weight
            if w > 0:
                for h in hg: h.remove([vi])
                fg.add([vi], w, 'ADD')
    rig.data.pose_position = old
    if np.abs(D).sum() > 0: _key(garment, name, D @ Mi.T, 1.0)
    return out


def _rigs(*objs):
    return list({m.object for o in objs for m in o.modifiers if m.type == 'ARMATURE' and m.object})


def jacobian(garment, eps=0.001):
    """per-vertex 3x3 d(world)/d(local rest) of the current evaluated garment (finite differences)"""
    n = len(garment.data.vertices); c0, _ = evaluated(garment); J = np.zeros((n, 3, 3))
    for ax in range(3):
        d = np.zeros((n, 3)); d[:, ax] = eps; k = _key(garment, '_kw_jac', d)
        c1, _ = evaluated(garment); J[:, :, ax] = (c1 - c0) / eps
        k.value = 0.0
    garment.shape_key_remove(garment.data.shape_keys.key_blocks['_kw_jac'])
    return J


def pose_delta(body, garment, cov, flip, nm, gap=GAP, its=3, visible=None, pull=PULL, pull_r=0.03, pull_max=0.025):
    """corrective shape key `nm` for the CURRENT pose (push out of the body, then the local pull). Returns (key, rest-space delta, pushed, pulled)"""
    tot = np.zeros((len(garment.data.vertices), 3)); k = None
    for it in range(its):
        bco, bP = evaluated(body); cco, cP = evaluated(garment)
        fv = face_vis(bP, visible)
        D, npush = push_field(cco, cP, edges(garment), bco, bP, cov if visible is None else cov[visible[cov]], flip, gap, fvis=fv)
        if npush == 0 and it: break
        J = jacobian(garment)
        dl = np.linalg.solve(J + np.eye(3) * 1e-9, D[:, :, None])[:, :, 0]
        dl[~np.isfinite(dl)] = 0; tot += dl
        k = _key(garment, nm, tot, 1.0)
        if it == 0: first = npush
    npull = 0
    for it in range(4 if pull else 0):   # local pull: a few visible skin verts still poking out through the cloth ->
        r = measure(body, garment, cov, flip, visible)   # move the cloth around each one out past it, smooth falloff
        pts = r.get('poke_vis_at'); 
        if pts is None or not len(pts) or len(pts) > pull: break
        bco, bP = evaluated(body); bn = vnormals(bco, bP); cco, _ = evaluated(garment)
        from mathutils.kdtree import KDTree
        kd = KDTree(len(bco))
        for j, c in enumerate(bco): kd.insert(V(c), j)
        kd.balance(); D = np.zeros_like(cco); ct = bvh(cco, evaluated(garment)[1])
        for p_, e_ in zip(pts, r['poke_vis_e']):
            loc = ct.find_nearest(V(p_))[0]; dv = np.array(p_) - np.array(loc); dd = np.linalg.norm(dv)
            nv = dv / dd if dd > 1e-6 else bn[kd.find(V(p_))[1]]   # cloth -> skin: the way the cloth must go
            amt = min(dd + gap + 0.001 * it, pull_max)
            d = np.linalg.norm(cco - p_, axis=1); w = np.clip(1 - d / pull_r, 0, 1) ** 2 * (3 - 2 * np.clip(1 - d / pull_r, 0, 1)) / 1.0
            D = np.where((w[:, None] * amt) > np.abs(D @ nv)[:, None], w[:, None] * amt * nv, D)
        J = jacobian(garment); dl = np.linalg.solve(J + np.eye(3) * 1e-9, D[:, :, None])[:, :, 0]
        dl[~np.isfinite(dl)] = 0; tot += dl; k = _key(garment, nm, tot, 1.0); npull += len(pts)
    return k, tot, first, npull


def pose_pass(body, garment, frames, cov, flip, gap=GAP, its=3, visible=None, pull=PULL, pull_r=0.03, pull_max=0.025):
    """per held pose: corrective key KW_Snug_f<frame>, 1 on that frame, 0 on every other listed frame (constant keys)"""
    sc = bpy.context.scene; out = {}; keys = {}
    for f in frames:
        t0 = time.time(); sc.frame_set(f); nm = f'KW_Snug_f{f}'
        for k_ in keys.values(): k_.value = 0.0
        k, tot, first, npull = pose_delta(body, garment, cov, flip, nm, gap, its, visible, pull, pull_r, pull_max)
        keys[f] = k; out[f] = dict(pushed=first, pulled=npull, s=round(time.time() - t0, 1))
    # frame keys: the key of frame f is 1 at f only (and 0 on the frames either side of the held-pose block)
    for f, k in keys.items():
        if k is None: continue
        for g in sorted(set(frames) | {min(frames) - 1, max(frames) + 1}):
            k.value = 1.0 if g == f else 0.0; k.keyframe_insert('value', frame=g)
        fc = garment.data.shape_keys.animation_data.action.fcurves.find(f'key_blocks["{k.name}"].value')
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return out


def clip_check(body, garment, frame_start, frame_end, cov=None, flip=1.0, step=1, visible=None):
    """scrub the frame range: worst cloth-inside-body depth (mm) + its frame, inside-vert count there; with cov also the
    worst covered-body-vert poking out through the cloth (two-way). visible: body vert mask as rendered (None = all)."""
    sc = bpy.context.scene; f0 = sc.frame_current; best = dict(worst_mm=0.0, frame=None, inside=0, poke_mm=0.0, poke_frame=None, poke=0)
    per = {}
    for f in range(frame_start, frame_end + 1, step):
        sc.frame_set(f); r = measure(body, garment, cov, flip, visible); per[f] = r
        if r['worst_mm'] > best['worst_mm'] or best['frame'] is None: best.update(worst_mm=r['worst_mm'], frame=f, inside=r['inside'])
        if r['worst_vis_mm'] > best.get('vis_worst_mm', 0.0) or 'vis_frame' not in best:
            best.update(vis_worst_mm=r['worst_vis_mm'], vis_frame=f, vis_inside=r['inside_vis'])
        if r['poke_mm'] > best['poke_mm']: best.update(poke_mm=r['poke_mm'], poke_frame=f, poke=r['poke'])
    sc.frame_set(f0); best['per_frame'] = per; return best


def contact_zone(bco, bP, visible=None, gap=GAP, ring=0.015):
    """body verts with no room for cloth: skin facing other skin closer than 2 gaps + 1 mm, or skin already inside another
    body part (the pose's own self-intersection, e.g. arm through the side of the chest), grown by `ring` (m)"""
    from mathutils.kdtree import KDTree
    bt = bvh(bco, bP); bn = vnormals(bco, bP); hit = []
    idx = np.arange(len(bco)) if visible is None else np.where(visible)[0]
    for i in idx:
        p = V(bco[i]); nv = V(bn[i])
        loc, no, fi, d = bt.ray_cast(p + nv * 1e-4, nv, 0.03)
        if loc is None: continue
        if d < 2 * gap + 0.001 or no.dot(nv) > 0: hit.append(i)   # near facing skin, or exiting another part from inside
    z = np.zeros(len(bco), bool)
    if not hit: return z
    kd = KDTree(len(hit))
    for j, i in enumerate(hit): kd.insert(V(bco[i]), j)
    kd.balance()
    for i in idx:
        if z[i]: continue
        if kd.find_range(V(bco[i]), ring): z[i] = True
    return z


def measure(body, garment, cov=None, flip=1.0, visible=None, tol=0.0):
    bco, bP = evaluated(body); cco, cP = evaluated(garment); bt = bvh(bco, bP)
    s, q, _ = signed(cco, bt); ins = ~np.isnan(s) & (s < -tol); fi = LAST_FI.copy()
    r = dict(inside=int(ins.sum()), inside1=int((~np.isnan(s) & (s < -0.001)).sum()), worst_mm=round(-1000 * float(s[ins].min()), 1) if ins.any() else 0.0)
    if ins.any():
        w = int(np.where(ins)[0][np.argmin(s[ins])]); r['worst_vert'] = w; r['worst_at'] = q[w]
    r['inside_vis'] = 0; r['worst_vis_mm'] = 0.0
    if visible is not None:
        fv = face_vis(bP, visible); iv = ins & (fi >= 0) & fv[np.maximum(fi, 0)]
        cz = contact_zone(bco, bP, visible); fz = np.array([bool(cz[list(pl)].any()) for pl in bP])
        ivf = iv & ~fz[np.maximum(fi, 0)]; r['ins_free_at'] = cco[ivf]
        r['inside_vis_free'] = int(ivf.sum()); r['worst_vis_free_mm'] = round(-1000 * float(s[ivf].min()), 1) if ivf.any() else 0.0
        r['contact_verts'] = int(cz.sum())
        r['ins_vis_at'] = cco[iv]; r['worst_vis_at'] = cco[np.where(iv)[0][np.argmin(s[iv])]] if iv.any() else None; r['inside_vis'] = int(iv.sum()); r['worst_vis_mm'] = round(-1000 * float(s[iv].min()), 1) if iv.any() else 0.0
    r['poke'] = 0; r['poke_mm'] = 0.0; r['poke_vis'] = 0; r['poke_vis_mm'] = 0.0
    if cov is not None and len(cov):
        ct = bvh(cco, cP); e = np.full(len(cov), np.nan); bn = vnormals(bco, bP)
        for j, bi in enumerate(cov):
            loc, no, fi, d = ct.ray_cast(V(bco[bi]), V(-bn[bi]), 0.03)   # crosses the cloth going inward => skin pokes out
            if loc is not None and (no * flip).dot(V(bn[bi])) > 0: e[j] = d   # hit the cloth's outer side
        pk = ~np.isnan(e) & (e > tol)
        r['poke'] = int(pk.sum()); r['poke_mm'] = round(1000 * float(e[pk].max()), 1) if pk.any() else 0.0
        if visible is not None:
            pv = pk & visible[cov]; r['poke_vis'] = int(pv.sum()); r['poke_vis_mm'] = round(1000 * float(e[pv].max()), 1) if pv.any() else 0.0
            pf = pv & ~cz[cov]; r['poke_vis_free'] = int(pf.sum()); r['poke_vis_free_mm'] = round(1000 * float(e[pf].max()), 1) if pf.any() else 0.0
            if pv.any(): r['poke_vis_at'] = bco[cov[pv]]; r['poke_vis_e'] = e[pv]
    return r


def curvature(co, E):
    """mean |umbrella Laplacian| (m): a fold-detail measure; drops when folds are ironed flat"""
    n = len(co); acc = np.zeros((n, 3)); deg = np.zeros(n)
    np.add.at(acc, E[:, 0], co[E[:, 1]]); np.add.at(acc, E[:, 1], co[E[:, 0]]); np.add.at(deg, E[:, 0], 1); np.add.at(deg, E[:, 1], 1)
    deg[deg == 0] = 1; return float(np.linalg.norm(co - acc / deg[:, None], axis=1).mean())


def visible_mask(body):
    """body verts kept by the body's enabled MASK modifiers (what the camera can ever see)"""
    n = len(body.data.vertices); keep = np.ones(n, bool)
    for m in body.modifiers:
        if m.type != 'MASK' or not m.show_render or not m.vertex_group: continue
        g = body.vertex_groups.get(m.vertex_group)
        if g is None: continue
        ing = np.zeros(n, bool)
        for v in body.data.vertices:
            for gg in v.groups:
                if gg.group == g.index and gg.weight > 0: ing[v.index] = True
        keep &= ~ing if m.invert_vertex_group else ing
    return keep


# ---------------------------------------------------------------- layers: garment against garment
LGAP = float(_os.environ.get('KW_SNUG_LGAP', '0.001'))     # clearance outer cloth (its inner shell) -> cloth under it (m)
LITS = int(_os.environ.get('KW_SNUG_LITS', '4'))         # push rounds per garment (each re-measured)
LMAX = float(_os.environ.get('KW_SNUG_LMAX', '0.03'))      # deepest cloth-in-cloth that is still pushed (deeper = left alone)
_RANK = (('PANTS', 0), ('JEANS', 0), ('SHORTS', 0), ('SKIRT', 0), ('CHINOS', 0), ('TROUSER', 0),
         ('PARKA', 3), ('COAT', 3), ('JACKET', 3), ('BLAZER', 3), ('KIMONO', 3), ('HAT', 9),
         ('SWEATER', 2), ('FLANNEL', 2), ('HOODIE', 2), ('CARDIGAN', 2),
         ('SHIRT', 1), ('TOP', 1), ('BLOUSE', 1), ('DRESS', 1))


def rank(g):
    n = g.name.upper()
    for k, r in _RANK:
        if k in n: return r
    return 1


def thick_in(g):
    """how far the garment's Solidify shell reaches INSIDE its mesh surface (m), in world scale"""
    t = 0.0
    for m in g.modifiers:
        if m.type == 'SOLIDIFY' and m.show_render:
            s = float(np.mean(g.matrix_world.to_scale())); o_ = m.offset * (1 if m.thickness >= 0 else -1) * g.get('kw_flip', 1.0)
            t = max(t, abs(m.thickness) * s * (1 - o_) / 2)
    return t


def _oriented(co, P, fl): return P if fl > 0 else [tuple(reversed(p)) for p in P]


def layer_order(garments, body=None):
    """inside-out: trousers, top, sweater, coat (name), but a pair whose rest geometry says the opposite (a shirt tucked
    into the trousers) keeps the geometric order. Returns the list, innermost first."""
    gs = sorted(garments, key=rank)
    if len(gs) < 2: return gs
    data = {}
    bt = bvh(*evaluated(body)) if body is not None else None
    for g in gs:
        c, P = evaluated(g); fl = winding(c, P, bt) if bt is not None else 1.0
        data[g.name] = (c, _oriented(c, P, fl), bvh(c, _oriented(c, P, fl)))
    def outside(a, b):   # share of a's verts near b that lie outside b
        c = data[a.name][0][::max(1, len(data[a.name][0]) // 1500)]; s, _, _ = signed(c, data[b.name][2], near=0.02)
        s = s[~np.isnan(s)]; return (float((s > 0).mean()), len(s)) if len(s) else (0.5, 0)
    for _ in range(len(gs)):
        sw = False
        for i in range(len(gs) - 1):
            a, b = gs[i], gs[i + 1]; ab, n1 = outside(a, b); ba, n2 = outside(b, a)
            if n1 + n2 > 60 and ab - ba > 0.5: gs[i], gs[i + 1] = b, a; sw = True   # a clearly lies over b
        if not sw: break
    return gs


def layer_field(outer, inners, gap=None, its=1):
    """world displacement pushing `outer` out over the garments in `inners` (current evaluated pose), smoothed over the
    outer's edge graph like the body push (folds move as a whole). Only visible parts of the inner cloth count."""
    global MAXPUSH, ISO
    if not inners: return None, 0
    oc, oP = evaluated(outer)
    co = []; P = []; vis = []
    for g in inners:
        c, p = evaluated(g); o = sum(len(x) for x in co); co.append(c); P += [tuple(i + o for i in pl) for pl in p]; vis.append(visible_mask(g))
    ico = np.concatenate(co); vis = np.concatenate(vis)
    fls = [g.get('kw_flip', 1.0) for g in inners]   # outward winding of each inner (set by wardrobe_hg.wear)
    P3 = []; o = 0
    for g, c, f_ in zip(inners, co, fls):
        _, p = evaluated(g); P3 += [tuple(i + o for i in (pl if f_ > 0 else tuple(reversed(pl)))) for pl in p]; o += len(c)
    ofl = outer.get('kw_flip', 1.0)
    cov = covered(ico, P3, oc, oP, ofl)
    gap = (thick_in(outer) + LGAP) if gap is None else gap
    m0, i0 = MAXPUSH, ISO; MAXPUSH = LMAX; ISO = 0
    try: D, n = push_field(oc, oP, edges(outer), ico, P3, cov[vis[cov]] if len(cov) else cov, ofl, gap, fvis=face_vis(P3, vis))
    finally: MAXPUSH, ISO = m0, i0
    return D, n


def layer_pass(garments, order=None, name='KW_Layer', key_delta=None, its=LITS):
    """push every garment out over the ones beneath it (current pose). key_delta=None: rest key `name` (world->local);
    key_delta=dict: add the rest-space deltas to it (pose corrective, via the Jacobian) and return it."""
    order = order or garments; out = {} if key_delta is None else key_delta; st = {}
    for j in range(1, len(order)):
        g = order[j]; tot = np.zeros((len(g.data.vertices), 3)) if key_delta is None else out.get(g.name, np.zeros((len(g.data.vertices), 3))).copy()
        npush = 0
        for it in range(its):
            D, n = layer_field(g, order[:j])
            if D is None or n == 0: break
            npush = max(npush, n)
            if _os.environ.get('KW_SNUG_LDBG'): print('LAYERDBG', g.name, 'it', it, 'pushed', n, 'max mm', round(1000 * float(np.linalg.norm(D, axis=1).max()), 1), flush=True)
            if key_delta is None:
                Mi = np.array(g.matrix_world.inverted())[:3, :3]; dl = D @ Mi.T
            else:
                J = jacobian(g); dl = np.linalg.solve(J + np.eye(3) * 1e-9, D[:, :, None])[:, :, 0]; dl[~np.isfinite(dl)] = 0
            tot += dl; _key(g, name, tot, 1.0)
        if npush or key_delta is not None: out[g.name] = tot
        st[g.name] = npush
    return out, st


def measure_layers(order, tol=0.0):
    """cloth against cloth, current pose, visible parts only: for each garment over the ones beneath it, the worst outer
    cloth inside an inner one (mm) and the worst inner cloth showing through the outer (mm). -> dict per outer garment."""
    res = {}
    for j in range(1, len(order)):
        g = order[j]; oc, oP = evaluated(g); ofl = g.get('kw_flip', 1.0); ovis = visible_mask(g); worst = (0.0, None); poke = (0.0, None)
        for h in order[:j]:
            ic, iP = evaluated(h); ifl = h.get('kw_flip', 1.0); ivis = visible_mask(h)
            it = bvh(ic, _oriented(ic, iP, ifl))
            s, q, _ = signed(oc, it, near=0.02); fi = LAST_FI.copy()
            fv = face_vis(iP, ivis); ok = ~np.isnan(s) & (s < -tol) & ovis & (fi >= 0) & fv[np.maximum(fi, 0)]
            # covered inner verts: does the outer's outer side lie under them? (inner cloth through the outer)
            cov = covered(ic, _oriented(ic, iP, ifl), oc, oP, ofl)
            if ok.any():
                w = float(-s[ok].min())
                if w > worst[0]: worst = (w, h.name)
            if len(cov):
                cov = cov[ivis[cov]]; ot = bvh(oc, _oriented(oc, oP, ofl)); inr = vnormals(ic, _oriented(ic, iP, ifl)); e = 0.0
                for bi in cov:
                    loc, no, fi_, d = ot.ray_cast(V(ic[bi]), V(-inr[bi]), 0.03)
                    if loc is not None and no.dot(V(inr[bi])) > 0 and ovis[list(oP[fi_])].all(): e = max(e, d)
                if e > poke[0]: poke = (e, h.name)
        res[g.name] = dict(in_mm=round(1000 * worst[0], 1), in_of=worst[1], through_mm=round(1000 * poke[0], 1), through_of=poke[1])
    return res


def layer_hide(order, tol=0.001, reach=0.03):
    """after the layer push, inner cloth still showing through an outer garment by more than tol, with that outer garment
    lying right under it (a ray from the inner vert inward meets the outer's outer side within reach): hide those inner
    verts for this pose (the camera then sees the outer garment there, never a hole). -> {garment name: bool mask}"""
    hide = {g.name: np.zeros(len(g.data.vertices), bool) for g in order}
    for j in range(1, len(order)):
        g = order[j]; oc, oP = evaluated(g); ofl = g.get('kw_flip', 1.0); ot = bvh(oc, _oriented(oc, oP, ofl)); ovis = visible_mask(g)
        for h in order[:j]:
            ic, iP = evaluated(h); ifl = h.get('kw_flip', 1.0); Pi = _oriented(ic, iP, ifl); inr = vnormals(ic, Pi)
            under = np.zeros(len(ic), bool); hit = np.zeros(len(ic), bool); dep = np.zeros(len(ic))
            cv = np.zeros(len(ic), bool); cv[covered(ic, Pi, oc, oP, ofl)] = True     # under this garment at all (as measured)
            for i in np.where(cv)[0]:
                loc, no, fi_, d = ot.ray_cast(V(ic[i] + inr[i] * 1e-4), V(-inr[i]), reach)
                if loc is None or not ovis[list(oP[fi_])].all(): continue
                hit[i] = True
                if no.dot(V(inr[i])) > 0: under[i] = True; dep[i] = d
            pk = under & (dep > tol)
            # outer cloth inside the inner one: the inner face over it is what shows -> its verts too (if the outer is under them)
            it = bvh(ic, Pi); s, _, _ = signed(oc, it, near=0.02); fi = LAST_FI.copy()
            for w in np.where(~np.isnan(s) & (s < -tol) & ovis & (fi >= 0))[0]:
                for v in Pi[fi[w]]:
                    if not hit[v] and not cv[v]:    # the outer sank inside: is it right under this inner vert?
                        loc, no, fi_, d = ot.ray_cast(V(ic[v] + inr[v] * 1e-4), V(-inr[v]), reach)
                        hit[v] = loc is not None and ovis[list(oP[fi_])].all()
                    if hit[v]: pk[v] = True
            hide[h.name] |= pk
    return hide


def set_hide(g, mask, group='kw_layer_hide'):
    vg = g.vertex_groups.get(group) or g.vertex_groups.new(name=group)
    vg.remove(list(range(len(g.data.vertices))))
    if mask is not None and mask.any(): vg.add([int(i) for i in np.where(mask)[0]], 1.0, 'REPLACE')
    m = g.modifiers.get(group)
    if m is None:
        m = g.modifiers.new(group, 'MASK'); m.vertex_group = group; m.invert_vertex_group = True; g.modifiers.move(g.modifiers.find(group), 0)
    m.show_viewport = m.show_render = mask is not None and bool(mask.any())
