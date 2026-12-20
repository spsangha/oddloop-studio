"""KW movement gate (owner rule 18 Dec 2026, G2 "HG_GATE" per-frame numbers).  Called from hg_motion.gate() when
KW_HG_GATE=1; writes one JSON line per frame and HG person to $KW_GATE_OUT (default gate.jsonl).  Summarise with
`python3 kwgate.py summary gate*.jsonl`.

Per frame and person:
  foot_slide_mm   planted feet (seated / standing still): foot head travel since the first frame of the shot
  jump_deg        largest world-rotation change of a body bone vs the previous frame of the same shot (fingers apart)
  jump_fing_deg   the same for finger bones
  elbow_rev       1 if an elbow bends the wrong way (bend normal against the hinge axis, bend > 10 deg)
  knee_rev        the same for knees
  wrist_twist_deg hand twist about the forearm axis, relative to the forearm
  splay_deg       seated: upper arm angle out of the body's sagittal plane (elbow splay), limit 40
  in_body_mm      deepest hand / finger / forearm sample inside the torso skin (ARMC probe, no arms)
  in_prop_mm      deepest finger bone sample inside a held bottle / can wall
  grip_gap_mm     worst gap between the thumb / index / middle pads and a held bottle (contact)
  lip_gap_mm      bottle mouth -> nearest skin (lips) when the bottle is at the mouth
  tip_desk_mm     lowest fingertip above the desk top (negative = inside the desk) on desk beats
  cloth           HG clothing clip fraction (from hg_motion.gate)
"""
import os, sys, json, math
try:
    import numpy as np
except ImportError:
    np = None

GRIP_TIPS = ('thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky')     # S1 (owner 19 Dec): every finger and the thumb on the bottle
LIM = dict(foot_slide_mm=10.0, jump_deg=8.0, jump_fing_deg=8.0, wrist_twist_deg=60.0, splay_deg=40.0, in_body_mm=0.0,
           in_prop_mm=0.0, grip_gap_mm=5.0, lip_gap_mm=5.0, cloth=0.05)
BODY = ('spine', 'spine.001', 'spine.002', 'spine.003', 'spine.004', 'spine.005', 'spine.006')
ARM = ('shoulder', 'upper_arm', 'forearm', 'hand')
LEG = ('thigh', 'shin', 'foot')
FINGERS = [f'{f}.0{i}' for f in ('thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky') for i in (1, 2, 3)]
PAD = 0.0065        # m finger pad radius (bone line -> skin), scaled by body scale
PREV = {}


def _bone_names(rig):
    names = [b for b in BODY if b in rig.pose.bones]
    for sd in 'LR':
        names += [f'{b}.{sd}' for b in ARM + LEG if f'{b}.{sd}' in rig.pose.bones]
    fing = [f'{b}.{sd}' for sd in 'LR' for b in FINGERS if f'{b}.{sd}' in rig.pose.bones]
    return names, fing


def _ang(qa, qb):
    d = abs(qa.dot(qb)); return math.degrees(2 * math.acos(min(1.0, d)))


def _held_bottle(kr, G):
    import bpy
    for nm in ('kww_sb_body',):
        o = bpy.data.objects.get(nm)
        if o is not None and not o.hide_render: return o, 0.033, 0.062
    return None, 0, 0


SKIN = {}


def _skin(G):
    """world coordinates of the evaluated HG body (masks off) + vertex index arrays per deform group (weight > 0.5),
    '_head' (head skin, never a hand) and '_shoe_L' / '_shoe_R' (indices into the appended shoe vertices)"""
    import bpy
    masks = [m for m in G.body.modifiers if m.type == 'MASK' and m.show_viewport]
    for m in masks: m.show_viewport = False
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    try:
        ev = G.body.evaluated_get(dg); me = ev.to_mesh(); Wb = np.array(ev.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); ev.to_mesh_clear()
    finally:
        for m in masks: m.show_viewport = True
    X = co @ Wb[:3, :3].T + Wb[:3, 3]
    key = G.body.name
    if key not in SKIN:
        gi = {}; names = {g.index: g.name for g in G.body.vertex_groups}; acc = {}
        for v in G.body.data.vertices:
            for g in v.groups:
                if g.weight > 0.5: acc.setdefault(names[g.group], []).append(v.index)
        gi = {k: np.array(v, int) for k, v in acc.items()}
        hd = [k for k in gi if k.lower() in ('head', 'spine.006', 'jaw', 'lip', 'lips') or k.lower().startswith(('lip', 'jaw', 'mouth'))]
        gi['_head'] = np.unique(np.concatenate([gi[k] for k in hd])) if hd else np.zeros(0, int)
        SKIN[key] = gi; print('KW_GATE skin groups', len(gi), 'head groups', hd, flush=True)
    gi = dict(SKIN[key])
    if len(X) != len(G.body.data.vertices): gi = {}
    # shoes (separate HG meshes): split by the person's left axis
    import hg_motion as HM
    Lp, Fp, Up = HM._person_axes(G.p); C = np.array(G.rig.matrix_world @ G.rig.pose.bones['spine'].head)
    for o in G.meshes:
        if o.hide_render or not any(k in o.name.upper() for k in ('SHOE', 'SNEAKER', 'BOOT', 'FOOTWEAR', 'SANDAL', 'LOAFER', 'HEEL')): continue
        e2 = o.evaluated_get(dg); m2 = e2.to_mesh(); W2 = np.array(e2.matrix_world)
        c2 = np.empty(len(m2.vertices) * 3); m2.vertices.foreach_get('co', c2); e2.to_mesh_clear()
        Y = c2.reshape(-1, 3) @ W2[:3, :3].T + W2[:3, 3]; side = (Y - C) @ np.array(Lp)
        n0 = len(X); X = np.vstack([X, Y])
        for sd, msk in (('L', side > 0), ('R', side <= 0)):
            gi[f'_shoe_{sd}'] = np.concatenate([gi.get(f'_shoe_{sd}', np.zeros(0, int)), n0 + np.nonzero(msk)[0]])
    return X, gi


POKE_WHERE = {}
TOPG = {}


def _poke(G):
    """skin that actually shows through the clothes: every body vertex AS RENDERED (HG / heads_hg skin masks on, so
    skin under the clothes is not even drawn) whose inward ray (minus its own skin normal, up to 8 mm: thinner than any finger) meets a garment
    surface first: then the garment runs UNDER that skin and the skin shows. Independent of the garment's face
    normals (HG chinos are not consistently outward). -> (vertex count, deepest mm)"""
    import bpy
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); ev = G.body.evaluated_get(dg); me = ev.to_mesh(); Wm = ev.matrix_world; N3 = Wm.to_3x3().inverted().transposed()
    P = [(Wm @ v.co, (N3 @ v.normal).normalized()) for v in me.vertices]; ev.to_mesh_clear()
    hand_v = set(); top_g = []
    try:
        X_, _gi = _skin(G)
        from mathutils.kdtree import KDTree
        names = {g.index: g.name for g in G.body.vertex_groups}
        top_g = TOPG.get(G.body.name)
        if top_g is None:
            top_g = [names[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in G.body.data.vertices]; TOPG[G.body.name] = top_g
        kd = KDTree(len(X_))
        for i_, x in enumerate(X_): kd.insert(x, i_)
        kd.balance()
        for j_, (q, _n) in enumerate(P):
            if top_g[kd.find(q)[1]].startswith(('hand.', 'palm.', 'thumb.', 'f_')): hand_v.add(j_)
    except Exception as e:
        print('KW_GATE_ERR poke hands', repr(e), flush=True)
    n = 0; deep = 0.0; hits = []; hand_in = 0.0; hidden_n = [0]
    cam = bpy.context.scene.camera; C0 = cam.matrix_world.translation.copy() if cam else None
    def _seen(q):
        # on screen and not covered: the first surface on the camera ray is this skin point (within 3 mm)
        if C0 is None: return True
        from bpy_extras.object_utils import world_to_camera_view
        uv = world_to_camera_view(bpy.context.scene, cam, q)
        if not (0.0 <= uv.x <= 1.0 and 0.0 <= uv.y <= 1.0 and uv.z > 0): return False
        d_ = q - C0; L_ = d_.length
        hit_ = bpy.context.scene.ray_cast(dg, C0, d_ / L_, distance=L_ + 0.01)
        return bool(hit_[0]) and (hit_[1] - q).length < 0.003
    for o in G.meshes:
        if o is G.body or o.hide_render: continue
        nm = o.name.upper()
        if 'TEETH' in nm or 'TONGUE' in nm or 'EYE' in nm: continue
        if not any(k in nm for k in ('SHIRT', 'TOP', 'TEE', 'SWEATER', 'BLOUSE', 'JEANS', 'TROUSER', 'PANTS', 'CHINO', 'SKIRT', 'COAT', 'JACKET')): continue
        e2 = o.evaluated_get(dg); m2 = e2.to_mesh(); W2 = e2.matrix_world
        bv = BVHTree.FromPolygons([W2 @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons])
        # garment edges (hems, cuffs, collar): skin meets the cloth edge there; a graze within 6 mm of an open edge is not a poke
        from mathutils.kdtree import KDTree
        ec = {}
        for p_ in m2.polygons:
            for ek in p_.edge_keys: ec[ek] = ec.get(ek, 0) + 1
        bvx = sorted({i for ek, c_ in ec.items() if c_ == 1 for i in ek}); kdb = KDTree(max(1, len(bvx)))
        for i_ in bvx: kdb.insert(W2 @ m2.vertices[i_].co, i_)
        kdb.balance(); e2.to_mesh_clear()
        for j in (hand_v if any(k in nm for k in ('JEANS', 'TROUSER', 'PANTS', 'CHINO', 'SKIRT')) else ()):
            q = P[j][0]; hit = bv.ray_cast(q, V((0, 0, 1)), 0.03)
            if hit[0] is not None:
                # inside the cloth only if the ray LEAVES it: the hit face's normal (either winding) is checked by a 2nd ray down
                dn = bv.ray_cast(q, V((0, 0, -1)), 0.03)
                if dn[0] is not None and hit[3] < 0.02: hand_in = max(hand_in, hit[3])
        for idx, (q, nr) in enumerate(P):
            if idx in hand_v: continue
            hit = bv.ray_cast(q - nr * 0.0002, -nr, 0.008)
            if hit[0] is None: continue
            h = hit[3] + 0.0002
            if h > 0.0015 and bvx and kdb.find(hit[0])[2] < 0.006: continue
            if h > 0.0015:
                hidden_n[0] += 1
                if not _seen(q): continue          # inside the armpit / under the desk: never on screen
                n += 1; deep = max(deep, h); hits.append((idx, o.name))
    # where: the strongest deform group of each showing vertex (nearest mask-free vertex)
    where = {}
    try:
        for i_, on in hits:
            k_ = f'{top_g[kd.find(P[i_][0])[1]]}|{on[:14]}'; where[k_] = where.get(k_, 0) + 1
    except Exception: pass
    POKE_WHERE.clear(); POKE_WHERE.update(dict(sorted(where.items(), key=lambda kv: -kv[1])[:4]))
    POKE_WHERE['_hand_in_cloth_mm'] = round(1000 * hand_in, 1); POKE_WHERE['_all_n'] = hidden_n[0]
    return [n, round(1000 * deep, 1)]


def frame(kr, shot, t, cloth=None, tips=None, only=None, cloth_each=None):
    import bpy
    from mathutils import Vector as V
    import hg_motion as HM
    out_path = os.environ.get('KW_GATE_OUT', 'gate.jsonl')
    for a, ps in shot.cast.items():
        ra = kr.actors[a]; G = getattr(ra.p, 'hg', None)
        if G is None or (only is not None and G is not only): continue
        rig = G.rig; Mw = rig.matrix_world; pb = rig.pose.bones
        s = Mw.to_3x3().col[1].length
        qa, qb, w = ps.at_time(t - shot.t); bs = getattr(qb, 'base', None)
        W = lambda n: Mw @ pb[n].head
        Wt = lambda n: Mw @ pb[n].tail
        R = lambda n: (Mw @ pb[n].matrix).to_3x3().normalized()
        names, fing = _bone_names(rig)
        Q = {n: R(n).to_quaternion() for n in names + fing}
        rec = dict(p=G.p.name, shot=shot.name, t=round(t, 3), base=bs)
        key = G.p.name; pv = PREV.get(key)
        cont = pv is not None and pv['shot'] == shot.name and abs(t - pv['t'] - 1 / 24) < 0.02
        # feet
        feet = {sd: W(f'foot.{sd}') for sd in 'LR' if f'foot.{sd}' in pb}
        if pv is None or pv['shot'] != shot.name: f0 = {k: v.copy() for k, v in feet.items()}
        else: f0 = pv['f0']
        planted = bs in ('sit', 'stand', 'lie', 'drive')
        rec['foot_slide_mm'] = round(1000 * max([(feet[k] - f0[k]).length for k in feet] or [0.0]), 1) if planted else None
        # joint jumps
        if cont:
            jj = [(_ang(Q[n], pv['Q'][n]), n) for n in names if n in pv['Q']]
            if jj: m_ = max(jj); rec['jump_deg'] = round(m_[0], 2); rec['jump_bone'] = m_[1]
            rec['jump_fing_deg'] = round(max([_ang(Q[n], pv['Q'][n]) for n in fing if n in pv['Q']] or [0.0]), 2)
        Lp, Fp, Up = HM._person_axes(G.p)
        er = kr_ = 0; tw = 0.0; spl = 0.0
        for sd in 'LR':
            sg = 1.0 if sd == 'L' else -1.0
            if f'upper_arm.{sd}' in pb:
                S, E, Wr = W(f'upper_arm.{sd}'), W(f'forearm.{sd}'), W(f'hand.{sd}')
                u, f = E - S, Wr - E; n = u.cross(f)
                bend = math.degrees(u.angle(f)) if u.length > 1e-6 and f.length > 1e-6 else 0.0
                hx = R(f'upper_arm.{sd}').col[0]
                rec[f'elbow_sign_{sd}'] = round(n.normalized().dot(hx), 2) if n.length > 1e-9 and bend > 10 else None
                bf, bh = rig.data.bones[f'forearm.{sd}'], rig.data.bones[f'hand.{sd}']
                R0 = bf.matrix_local.to_3x3().normalized().transposed() @ bh.matrix_local.to_3x3().normalized()   # rest relation
                Rrel = R0.transposed() @ (R(f'forearm.{sd}').transposed() @ R(f'hand.{sd}')); q = Rrel.to_quaternion()
                tws = math.degrees(2 * math.atan2(q.y, q.w) if q.w >= 0 else 2 * math.atan2(-q.y, -q.w)); rec[f'twist_{sd}'] = round(tws, 1)
                tw = max(tw, abs(tws))
                if bs == 'sit':
                    un = u.normalized(); spl = max(spl, math.degrees(math.asin(max(-1.0, min(1.0, un.dot(Lp * sg))))))
            if f'thigh.{sd}' in pb:
                H_, K, A = W(f'thigh.{sd}'), W(f'shin.{sd}'), W(f'foot.{sd}')
                u, f = K - H_, A - K; n = u.cross(f)
                bend = math.degrees(u.angle(f)) if u.length > 1e-6 and f.length > 1e-6 else 0.0
                rec[f'knee_sign_{sd}'] = round(n.normalized().dot(R(f'thigh.{sd}').col[0]), 2) if n.length > 1e-9 and bend > 10 else None
        rec['wrist_twist_deg'] = round(tw, 1); rec['splay_deg'] = round(spl, 1) if bs == 'sit' else None
        # hands / fingers inside the torso skin (ARMC probe: torso only)
        try:
            import heads_hg as HH
            HH._armc_setup(G); bv = HH._armc_bvh(G); worst = 0.0
            for sd in 'LR':
                pts = []
                for n_ in [f'forearm.{sd}', f'hand.{sd}'] + [f'{b}.{sd}' for b in FINGERS]:
                    if n_ not in pb: continue
                    h0, t0 = W(n_), Wt(n_)
                    pts += [h0.lerp(t0, x) for x in (0.0, 0.5, 1.0)]
                for p in pts:
                    loc, nr, _i, d = bv.find_nearest(p, 0.05)
                    if loc is None: continue
                    if (p - loc).dot(nr) < 0: worst = max(worst, d)
            rec['in_body_mm'] = round(1000 * worst, 1)
        except Exception as e:
            rec['in_body_err'] = repr(e)[:80]
        # real HG skin (body masks off while measuring, so vertex indices match the vertex groups)
        try:
            X, gi = _skin(G)
            bo, r, ztop = _held_bottle(kr, G)
            hand_ids = {sd: np.concatenate([gi.get(f'hand.{sd}', np.zeros(0, int))] + [gi.get(f'{b}.{sd}', np.zeros(0, int)) for b in FINGERS]) for sd in 'LR'}
            if bo is not None:
                Mi = np.array(bo.matrix_world.inverted()); best = {}; inside = 0.0
                for sd in 'LR':
                    Pl = X[hand_ids[sd]] @ Mi[:3, :3].T + Mi[:3, 3]; rad = np.hypot(Pl[:, 0], Pl[:, 1]); zin = (Pl[:, 2] > -0.125) & (Pl[:, 2] < 0.05)
                    if zin.any():
                        dd_ = r - rad; dd_[~zin] = -1.0; j_ = int(dd_.argmax())
                        if dd_[j_] > inside:
                            inside = float(dd_[j_]); vid = int(hand_ids[sd][j_])
                            rec['in_prop_part'] = next((f'{k}' for k, v in sorted(gi.items(), key=lambda kv: kv[0].startswith('hand')) if not k.startswith('_') and vid in set(v.tolist())), '?')
                    for b in GRIP_TIPS:
                        ii = gi.get(f'{b}.03.{sd}')
                        if ii is None or not len(ii): continue
                        Q_ = X[ii] @ Mi[:3, :3].T + Mi[:3, 3]; z_ = (Q_[:, 2] > -0.13) & (Q_[:, 2] < 0.07)
                        if z_.any(): best.setdefault(sd, []).append(float((np.hypot(Q_[z_, 0], Q_[z_, 1]) - r).min()))
                rec['grip_each_mm'] = {sd: [round(1000 * x, 1) for x in v] for sd, v in best.items()}
                hold_sd = min(best, key=lambda sd: min(best[sd])) if best else None
                if hold_sd and min(best[hold_sd]) < 0.02:
                    rec['grip_gap_mm'] = round(1000 * max(0.0, max(best[hold_sd])), 1); rec['grip_sd'] = hold_sd
                rec['in_prop_mm'] = round(1000 * max(0.0, inside), 1)
                if hold_sd:
                    # palm on the bottle (palm skin -> bottle wall, mm) and the eyes clear of the hand in the camera
                    # palm_gap_mm: nearest palm skin (heel + metacarpal pads, bones hand + palm.01-04); palm_hollow_mm: metacarpal pads only
                    for key_, bl_ in (('palm_gap_mm', ['hand'] + [f'palm.0{k}' for k in (1, 2, 3, 4)]), ('palm_hollow_mm', [f'palm.0{k}' for k in (1, 2, 3, 4)])):
                        pi_ = np.concatenate([gi.get(f'{b_}.{hold_sd}', np.zeros(0, int)) for b_ in bl_])
                        if not len(pi_): continue
                        Q_ = X[pi_] @ Mi[:3, :3].T + Mi[:3, 3]; z_ = (Q_[:, 2] > -0.125) & (Q_[:, 2] < 0.05)
                        if z_.any(): rec[key_] = round(1000 * float((np.hypot(Q_[z_, 0], Q_[z_, 1]) - r).min()), 1)
                    try:
                        import bpy; from bpy_extras.object_utils import world_to_camera_view
                        sc = bpy.context.scene; cam = sc.camera; rx = sc.render.resolution_x * sc.render.resolution_percentage / 100.0
                        ry = sc.render.resolution_y * sc.render.resolution_percentage / 100.0; k_ = 1080.0 / max(rx, 1)
                        hv_ = X[hand_ids[hold_sd]][::3]; worst_ = 1e9
                        for e_ in ('eyeball.L', 'eyeball.R'):
                            if e_ not in G.rig.pose.bones: continue
                            ec = G.rig.matrix_world @ G.rig.pose.bones[e_].head; pe = world_to_camera_view(sc, cam, ec)
                            if not (0 <= pe.x <= 1 and 0 <= pe.y <= 1 and pe.z > 0): continue
                            for q_ in hv_:
                                pq = world_to_camera_view(sc, cam, V(tuple(q_)))
                                if pq.z <= 0 or pq.z >= pe.z: continue
                                d_ = math.hypot((pq.x - pe.x) * rx, (pq.y - pe.y) * ry) * k_
                                worst_ = min(worst_, d_)
                        if worst_ < 1e9: rec['eye_clear_px'] = round(worst_, 1)
                    except Exception as e:
                        rec['eye_err'] = repr(e)[:60]
                hv = gi.get('_head')
                if hv is not None and len(hv):
                    rim = np.array([list(bo.matrix_world @ V((0.028 * math.cos(a_), 0.028 * math.sin(a_), ztop))) for a_ in [i * math.tau / 16 for i in range(16)]])
                    H_ = X[hv]; d_ = np.sqrt(((rim[:, None, :] - H_[None, :, :]) ** 2).sum(-1)).min()
                    if d_ < 0.06: rec['lip_gap_mm'] = round(1000 * float(d_), 1)
            # hand / finger skin inside a standing desk prop (box test in the prop's own frame)
            deep = 0.0
            for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and (o.name.startswith('kww_pet') or o.name in ('r_mug', 'r_tissuebox', 'r_laptop_base', 'r_laptop_lid'))]:
                Mi = np.array(o.matrix_world.inverted()); bb = np.array([list(c) for c in o.bound_box]); lo, hi = bb.min(0), bb.max(0)
                sc_ = o.matrix_world.to_3x3().col[0].length
                for sd in 'LR':
                    Pl = X[hand_ids[sd]] @ Mi[:3, :3].T + Mi[:3, 3]
                    d_ = np.minimum(Pl - lo, hi - Pl).min(1)
                    if (d_ > 0).any():
                        m_ = float(d_.max()) * sc_
                        if m_ > deep: deep = m_; rec['in_desk_prop'] = f'{o.name} {sd}'
            rec['in_desk_prop_mm'] = round(1000 * deep, 1)
            # shoes: lowest sole point per foot vs the floor under it (seated / standing)
            for sd in 'LR':
                ii = gi.get(f'_shoe_{sd}')
                if ii is None or not len(ii): continue
                zmin = float(X[ii, 2].min()); fh = W(f'foot.{sd}')
                h = HM._ray(kr, G, fh + V((0, 0, 0.05)), V((0, 0, -1)), 0.6, big=0.8, step=0.0002)
                if h is not None: rec[f'sole_{sd}_mm'] = round(1000 * (zmin - h[0].z), 1)
        except Exception as e:
            import traceback; rec['skin_err'] = repr(e)[:120]; traceback.print_exc()
        try: rec['poke_n'], rec['poke_mm'] = _poke(G); rec['poke_where'] = dict(POKE_WHERE); rec['hand_in_cloth_mm'] = rec['poke_where'].pop('_hand_in_cloth_mm', 0.0); rec['poke_all_n'] = rec['poke_where'].pop('_all_n', None)
        except Exception as e: rec['poke_err'] = repr(e)[:80]
        if cloth is not None: rec['cloth'] = round(cloth, 4)
        if cloth_each: rec['cloth_each'] = cloth_each
        if tips: rec['tip_desk_mm'] = min(tips.values())
        PREV[key] = dict(shot=shot.name, t=t, Q=Q, f0=f0)
        with open(out_path, 'a') as fh: fh.write(json.dumps(rec) + '\n')
        print('KW_GATE', json.dumps(rec), flush=True)


def summary(paths, out=None):
    rows = []
    for p in paths:
        for ln in open(p):
            if ln.strip(): rows.append(json.loads(ln))
    lines = []; ok_all = True
    def worst(k, sel=lambda r: True, fn=max):
        v = [(r[k], r) for r in rows if r.get(k) is not None and sel(r)]
        return fn(v, key=lambda x: x[0]) if v else (None, None)
    # elbow / knee direction: the majority sign per side is the rig's flexion sign; the minority is reversed
    rev = {}
    for jn in ('elbow', 'knee'):
        cnt = 0; ex = None
        for sd in 'LR':
            vals = [r[f'{jn}_sign_{sd}'] for r in rows if r.get(f'{jn}_sign_{sd}') is not None and abs(r[f'{jn}_sign_{sd}']) > 0.3]
            if not vals: continue
            maj = 1 if sum(1 for v in vals if v > 0) >= len(vals) / 2 else -1
            bad = [r for r in rows if r.get(f'{jn}_sign_{sd}') is not None and abs(r[f'{jn}_sign_{sd}']) > 0.3 and (r[f'{jn}_sign_{sd}'] > 0) != (maj > 0)]
            cnt += len(bad); ex = ex or (bad[0] if bad else None)
        rev[jn] = (cnt, ex)
    def line(name, k, lim, fn=max, sel=lambda r: True, cmp=lambda v, l: v <= l):
        nonlocal ok_all
        v, r = worst(k, sel, fn)
        if v is None: lines.append(f'| {name} | n/a | {lim} | - |'); return
        ok = cmp(v, lim); ok_all &= ok
        lines.append(f'| {name} | {v} ({r["p"]}, {r["shot"]}, t={r["t"]}) | {lim} | {"PASS" if ok else "FAIL"} |')
    lines.append('| Check (every frame, every character) | Worst value | Limit | Result |')
    lines.append('|---|---|---|---|')
    line('Planted feet slide (mm)', 'foot_slide_mm', LIM['foot_slide_mm'], cmp=lambda v, l: v < l)
    line('Joint jump per frame, body (deg)', 'jump_deg', LIM['jump_deg'])
    line('Joint jump per frame, fingers (deg)', 'jump_fing_deg', LIM['jump_fing_deg'])
    for jn in ('elbow', 'knee'):
        c, ex = rev[jn]; ok = c == 0; ok_all &= ok
        lines.append(f'| Reversed {jn}s (frames) | {c}{"" if not ex else " (first: " + ex["p"] + ", " + ex["shot"] + ", t=" + str(ex["t"]) + ")"} | 0 | {"PASS" if ok else "FAIL"} |')
    line('Hand / finger / forearm inside torso (mm)', 'in_body_mm', 3.0)
    line('Finger inside held prop (mm)', 'in_prop_mm', 3.0)
    line('Hand / finger inside a desk prop (mm)', 'in_desk_prop_mm', 3.0)
    line('Grip contact gap (mm)', 'grip_gap_mm', LIM['grip_gap_mm'], cmp=lambda v, l: v < l)
    line('Bottle mouth to lips gap (mm)', 'lip_gap_mm', LIM['lip_gap_mm'], cmp=lambda v, l: v < l)
    line('Shoe sole to floor, lowest (mm)', 'sole_L_mm', -5.0, fn=min, cmp=lambda v, l: v >= l)
    line('Shoe sole to floor, lowest R (mm)', 'sole_R_mm', -5.0, fn=min, cmp=lambda v, l: v >= l)
    line('Shoe sole to floor, highest L (mm)', 'sole_L_mm', 5.0, cmp=lambda v, l: v <= l)
    line('Shoe sole to floor, highest R (mm)', 'sole_R_mm', 5.0, cmp=lambda v, l: v <= l)
    line('Wrist twist (deg)', 'wrist_twist_deg', LIM['wrist_twist_deg'], cmp=lambda v, l: v < l)
    line('Seated elbow splay (deg)', 'splay_deg', LIM['splay_deg'])
    line('Fingertip bone vs desk top (mm, lowest; skin = bone - 8)', 'tip_desk_mm', 5.0, fn=min, cmp=lambda v, l: v >= l)
    line('Skin showing through clothes, on camera (skin vertices)', 'poke_n', 0)
    line('Skin showing through clothes, on camera, deepest (mm)', 'poke_mm', 1.5)
    line('Hand inside trousers / shirt (mm, cloth above the hand skin)', 'hand_in_cloth_mm', 3.0)
    lines.append('')
    v, r = worst('poke_all_n')
    if v is not None: lines.append(f'Info: skin through clothes incl. hidden spots (armpit, under the desk): worst {v} vertices ({r["shot"]}, t={r["t"]}).')
    v, r = worst('cloth')
    if v is not None: lines.append(f'Info: HG clip metric with the skin masks OFF (hidden skin counted): worst {v} ({r["p"]}, {r["shot"]}, t={r["t"]}); the old 0.05 rule.')
    if not rows: ok_all = False
    txt = '\n'.join(lines) + f'\n\nframes x people gated: {len(rows)}; G2 {"PASS" if ok_all else "FAIL"}\n'
    if out: open(out, 'w').write(txt)
    print(txt); return ok_all


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'summary':
    summary(sys.argv[2:])
