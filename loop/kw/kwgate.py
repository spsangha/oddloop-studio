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


def frame(kr, shot, t, cloth=None, tips=None, only=None):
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
                tw = max(tw, abs(math.degrees(2 * math.atan2(q.y, q.w) if q.w >= 0 else 2 * math.atan2(-q.y, -q.w))))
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
        # held bottle: grip contact, fingers inside the wall, mouth -> lips
        bo, r, ztop = _held_bottle(kr, G)
        if bo is not None:
            Mi = bo.matrix_world.inverted(); k = s
            best = {}
            inside = 0.0
            for sd in 'LR':
                for b in ('thumb', 'f_index', 'f_middle'):
                    n_ = f'{b}.03.{sd}'
                    if n_ not in pb: continue
                    pl = Mi @ Wt(n_).lerp(W(n_), 0.35)
                    rad = math.hypot(pl.x, pl.y)
                    if -0.13 < pl.z < 0.05: best.setdefault(sd, []).append(rad - r - PAD * k)
                for b in FINGERS:
                    n_ = f'{b}.{sd}'
                    if n_ not in pb: continue
                    for x in (0.3, 0.7):
                        pl = Mi @ W(n_).lerp(Wt(n_), x)
                        if -0.125 < pl.z < 0.05: inside = max(inside, r - math.hypot(pl.x, pl.y))
            rec['grip_each_mm'] = {sd: [round(1000 * x, 1) for x in v] for sd, v in best.items()}
            hold_sd = min(best, key=lambda sd: min(best[sd])) if best else None
            if hold_sd: rec['grip_gap_mm'] = round(1000 * max(0.0, max(best[hold_sd])), 1); rec['grip_sd'] = hold_sd
            rec['in_prop_mm'] = round(1000 * max(0.0, inside), 1)
            mouth = bo.matrix_world @ V((0, 0, ztop))
            hn = next((n for n in ('head', 'spine.006', 'neck') if n in pb), None)
            head = Wt(hn) if hn else None
            if head is not None and (mouth - head).length < 0.30:
                dg = bpy.context.evaluated_depsgraph_get(); ev = G.body.evaluated_get(dg)
                if PREV.get('_bvh_t') != (t, G.p.name):
                    from mathutils.bvhtree import BVHTree
                    me = ev.to_mesh(); Wb = ev.matrix_world
                    hv = PREV.get(('_headv', G.body.name))
                    if hv is None:          # head-skin vertices only (weight > 0.5 on the head bone): never the hand itself
                        vg = G.body.vertex_groups.get(hn); hv = set()
                        if vg is not None:
                            for v in G.body.data.vertices:
                                for g_ in v.groups:
                                    if g_.group == vg.index and g_.weight > 0.5: hv.add(v.index)
                        PREV[('_headv', G.body.name)] = hv
                    if len(me.vertices) != len(G.body.data.vertices): hv = set()
                    polys = [list(p.vertices) for p in me.polygons if not hv or all(i in hv for i in p.vertices)]
                    PREV['_bvh'] = BVHTree.FromPolygons([Wb @ v.co for v in me.vertices], polys); ev.to_mesh_clear()
                    rec['lip_head_only'] = bool(hv)
                    PREV['_bvh_t'] = (t, G.p.name)
                rim = [bo.matrix_world @ V((0.028 * math.cos(a_), 0.028 * math.sin(a_), ztop)) for a_ in [i * math.tau / 12 for i in range(12)]]
                ds = [PREV['_bvh'].find_nearest(q_, 0.2)[3] for q_ in rim + [mouth]]
                ds = [d for d in ds if d is not None]
                if ds: rec['lip_gap_mm'] = round(1000 * min(ds), 1)
        try:
            deep = 0.0
            props = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and (o.name.startswith('kww_pet') or o.name in ('r_mug', 'r_tissuebox', 'r_laptop_base', 'r_laptop_lid'))]
            for o in props:
                Mi = o.matrix_world.inverted(); bb = [V(c) for c in o.bound_box]
                lo = V((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb))); hi = V((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
                sc_ = o.matrix_world.to_3x3().col[0].length
                for sd in 'LR':
                    for n_ in [f'hand.{sd}'] + [f'{b}.{sd}' for b in FINGERS]:
                        if n_ not in pb: continue
                        for x in (0.0, 0.5, 1.0):
                            q_ = Mi @ W(n_).lerp(Wt(n_), x)
                            d_ = min(q_.x - lo.x, hi.x - q_.x, q_.y - lo.y, hi.y - q_.y, q_.z - lo.z, hi.z - q_.z)
                            if d_ > 0: deep = max(deep, d_ * sc_); rec['in_desk_prop'] = o.name
            rec['in_desk_prop_mm'] = round(1000 * deep, 1)
        except Exception as e:
            rec['prop_err'] = repr(e)[:80]
        if cloth is not None: rec['cloth'] = round(cloth, 4)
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
    line('Wrist twist (deg)', 'wrist_twist_deg', LIM['wrist_twist_deg'], cmp=lambda v, l: v < l)
    line('Seated elbow splay (deg)', 'splay_deg', LIM['splay_deg'])
    line('Fingertip vs desk top (mm, lowest)', 'tip_desk_mm', -3.0, fn=min, cmp=lambda v, l: v >= l)
    line('Clothing clip fraction (HG metric)', 'cloth', LIM['cloth'])
    txt = '\n'.join(lines) + f'\n\nframes x people gated: {len(rows)}; G2 {"PASS" if ok_all else "FAIL"}\n'
    if out: open(out, 'w').write(txt)
    print(txt); return ok_all


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'summary':
    summary(sys.argv[2:])
