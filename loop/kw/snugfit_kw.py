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

GAP = 0.002          # target clearance cloth -> skin (m)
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
    need[need > MAXPUSH] = 0.0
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


def pose_pass(body, garment, frames, cov, flip, gap=GAP, its=3, visible=None):
    """per held pose: corrective key KW_Snug_f<frame>, 1 on that frame, 0 on every other listed frame (constant keys)"""
    sc = bpy.context.scene; out = {}; keys = {}
    for f in frames:
        t0 = time.time(); sc.frame_set(f); nm = f'KW_Snug_f{f}'
        for k_ in keys.values(): k_.value = 0.0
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
        keys[f] = k; out[f] = dict(pushed=first, s=round(time.time() - t0, 1))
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
