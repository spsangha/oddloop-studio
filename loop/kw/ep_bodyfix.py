"""Ben body realism test (test branch only, never published): the same 5 stills rendered twice, 'now' (kit as is) and 'fixed'
(load-time changes on the in-memory copy only; the cast .blend is never saved, no cast data is written to the repo).

    ONLY=9,27,45,63,81 KW_HEADS=humgen blender -b -P loop/kw/ep_bodyfix.py -- frames 0 1
    -> frames/now_fNNNN.png and frames/fixed_fNNNN.png (the parent runs two child blenders)

Tiles: standing front, standing three-quarter, seated front, seated three-quarter, right hand close.
Prints 'Saved-diag' (shape keys, modifiers, shoe material) and 'Saved-meas' (body ratios) lines for the notes.
"""
import sys, os, json, math, subprocess, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = os.environ.get('KW_BF_MODE')
log = lambda *a: print('Saved-' + ' '.join(str(x) for x in a), flush=True)

if MODE is None:      # ---------- parent: two child renders
    import bpy
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'frames'; os.makedirs(out, exist_ok=True)
    for m in ('now', 'fixed'):
        tmp = f'/tmp/bf_{m}'; shutil.rmtree(tmp, ignore_errors=True)
        env = dict(os.environ, KW_BF_MODE=m, KW_NOCHECK='1')
        r = subprocess.run([bpy.app.binary_path, '-b', '-P', os.path.abspath(__file__), '--', tmp, '0', '1'], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for ln in r.stdout.splitlines():
            if any(k in ln for k in ('Saved-', 'Error', 'Traceback', 'line ', 'humgen fit')) or ln.startswith('frame '): print(f'[{m}] {ln}'[:3000], flush=True)
        for f in glob.glob(os.path.join(tmp, 'f*.png')): shutil.move(f, os.path.join(out, f'{m}_{os.path.basename(f)}'))
        print(f'Saved-run {m} exit {r.returncode}', flush=True)
    sys.exit(0)

import kwkit as KW
SHOT = 0.75
ep = KW.Episode('ep_bodyfix', voice_lines=["Body test."], duration=5 * SHOT + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
st = KW.pose('stand', at='stand', face='calm')
TILES = [('stand_front', 'street', st, KW.cam.wide(ben, side=0, push=0.0)),
         ('stand_3q', 'street', st, KW.cam.wide(ben, side=35, push=0.0)),
         ('sit_front', 'hospital', KW.pose('sit', at='bed_sit', face='calm'), KW.cam.medium(ben, side=0, push=0.0)),
         ('sit_3q', 'hospital', KW.pose('sit', at='bed_sit', face='calm'), KW.cam.medium(ben, side=35, push=0.0)),
         ('hand_r', 'street', st, KW.cam.part(ben, 'wrist_r', push=0.0, aim_dz=-0.09, dist=0.42, fstop=5.6, front=True, side=-40))]
for i, (nm, set_, pose_, cam_) in enumerate(TILES):
    ep.shot(round(i * SHOT, 3), nm, set=set_, cast={ben: pose_}, cam=cam_)

import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import heads_hg as HGH, kwrun

MUSCLE = ('muscl', 'chest', 'pec', 'shoulder', 'delt', 'bodybuild', 'athlet', 'bicep', 'arm_size', 'upper_body', 'v_shape')
# relaxed hand (deg flexion per joint, index..pinky; MCP, PIP, DIP) - standard resting-hand cascade, more curl toward the pinky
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
        log('diag', o.name, 'mods', [(m.type, m.name, getattr(m, 'vertex_group', ''), getattr(m, 'invert_vertex_group', None)) for m in o.modifiers],
            'keys', keys[:40], 'nkeys', len(kb), 'driven', len(dv))
    for o in G.meshes:
        if any(k in o.name.upper() for k in ('SHOE', 'SNEAKER')):
            for m in o.data.materials:
                if m and m.use_nodes:
                    log('diag shoe mat', m.name, [(n.type, n.name, getattr(getattr(n, 'image', None), 'name', ''),
                         getattr(getattr(getattr(n, 'image', None), 'colorspace_settings', None), 'name', '')) for n in m.node_tree.nodes][:30])
                    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if b and b.inputs['Base Color'].links: log('diag shoe base <-', b.inputs['Base Color'].links[0].from_node.name)


def fix_build(p, G):
    tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
    # 1. body build toward average: halve non-driven muscle/chest/shoulder keys (body + same-named keys on the clothes)
    ch = []
    for k in (G.body.data.shape_keys.key_blocks if G.body.data.shape_keys else []):
        if k.name in driven(G.body) or not any(w in k.name.lower() for w in MUSCLE) or k.value < 0.05: continue
        new = round(k.value * 0.5, 3); ch.append((k.name, round(k.value, 3), new))
        for o in G.meshes:
            kb = o.data.shape_keys.key_blocks if o.data.shape_keys else None
            if kb and k.name in kb: kb[k.name].value = new
    log('fix build keys', ch)
    bpy.context.view_layer.update()
    # 2. tee lies on the body in POSE too: shrinkwrap (outside, 6 mm) weighted by the rest stand-off, cuffs/hem/neck kept
    if tee is not None:
        dg = bpy.context.evaluated_depsgraph_get()
        bw = HGH._verts_world(G.body, dg); tw = HGH._verts_world(tee, dg)
        bt = BVHTree.FromPolygons([V(x) for x in bw], [list(pl.vertices) for pl in G.body.data.polygons])
        ec = {}
        for pl in tee.data.polygons:
            vs = list(pl.vertices)
            for a_, b_ in zip(vs, vs[1:] + vs[:1]): e = (min(a_, b_), max(a_, b_)); ec[e] = ec.get(e, 0) + 1
        bnd = [v for e, c_ in ec.items() if c_ == 1 for v in e]
        from mathutils.kdtree import KDTree
        kb_ = KDTree(max(1, len(bnd))); [kb_.insert(V(tw[v]), i) for i, v in enumerate(bnd)]; kb_.balance()
        vg = tee.vertex_groups.get('kw_bf_wrap') or tee.vertex_groups.new(name='kw_bf_wrap'); n = 0; ds = []
        for i, c in enumerate(tw):
            q = bt.find_nearest(V(c))
            if q[0] is None: continue
            d = q[3]; ds.append(d)
            w = min(0.85, max(0.0, (d - 0.008) / 0.02)) * min(1.0, max(0.0, (kb_.find(V(c))[2] - 0.02) / 0.04)) if bnd else 0
            if w > 0: vg.add([i], w, 'REPLACE'); n += 1
        m = tee.modifiers.new('kw_bf_wrap', 'SHRINKWRAP'); m.target = G.body; m.wrap_method = 'NEAREST_SURFACEPOINT'
        m.wrap_mode = 'OUTSIDE_SURFACE'; m.offset = 0.006; m.vertex_group = vg.name
        idx = next((j for j, mm in enumerate(tee.modifiers) if mm.type in ('SUBSURF', 'MULTIRES', 'SOLIDIFY')), None)
        if idx is not None:
            try: tee.modifiers.move(len(tee.modifiers) - 1, idx)
            except Exception as e: log('fix wrap move failed', repr(e))
        log('fix tee wrap', tee.name, 'verts weighted', n, 'rest standoff median/p95 mm', round(1000 * float(np.median(ds)), 1),
            round(1000 * float(np.percentile(ds, 95)), 1), 'mods', [mm.type for mm in tee.modifiers])
    # 4. neck/collar gap: un-hide 2 rings of masked body verts around the visible region near the neckline
    sz = max((G.rest_world[f'upper_arm.{s}'][0].z for s in 'LR'))
    me = G.body.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    Mw = G.body.matrix_world
    for md in [m for m in G.body.modifiers if m.type == 'MASK' and m.vertex_group and m.show_render]:
        g = G.body.vertex_groups.get(md.vertex_group)
        if g is None: continue
        inv = md.invert_vertex_group; gi = g.index
        def ing(v):
            for e in me.vertices[v.index].groups:
                if e.group == gi and e.weight > md.threshold: return True
            return False
        hidden = {v.index for v in bm.verts if (ing(v) if inv else not ing(v))}
        near = [v for v in bm.verts if v.index in hidden and (Mw @ v.co).z > sz - 0.04 and abs((Mw @ v.co).x - Mw.translation.x) < 0.13]
        ring = set()
        frontier = {v.index for v in near if any(e.other_vert(v).index not in hidden for e in v.link_edges)}
        ring |= frontier
        for _ in range(1):
            nxt = set()
            for vi in frontier:
                for e in bm.verts[vi].link_edges:
                    o_ = e.other_vert(bm.verts[vi]).index
                    if o_ in hidden and o_ not in ring and (Mw @ bm.verts[o_].co).z > sz - 0.04: nxt.add(o_)
            ring |= nxt; frontier = nxt
        if inv: g.remove(list(ring))
        else: g.add(list(ring), 1.0, 'REPLACE')
        log('fix neck mask', md.name, md.vertex_group, 'invert', inv, 'hidden', len(hidden), 'un-hidden at collar', len(ring))
    bm.free()
    # 3. shoes: base colour toward plain dark leather (keeps the normal/roughness maps)
    for o in G.meshes:
        if not any(k in o.name.upper() for k in ('SHOE', 'SNEAKER')): continue
        for mt in o.data.materials:
            if not (mt and mt.use_nodes): continue
            N, L = mt.node_tree.nodes, mt.node_tree.links
            b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
            if b is None or 'kw_bf_leather' in N: continue
            mx = N.new('ShaderNodeMix'); mx.name = 'kw_bf_leather'; mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = 0.7
            mx.inputs['B'].default_value = (0.075, 0.05, 0.038, 1)
            if b.inputs['Base Color'].links: L.new(b.inputs['Base Color'].links[0].from_socket, mx.inputs['A'])
            else: mx.inputs['A'].default_value = b.inputs['Base Color'].default_value
            L.new(mx.outputs['Result'], b.inputs['Base Color'])
            log('fix shoe mat', mt.name)


_graft = HGH.graft
def graft(kr, ra, role):
    G = _graft(kr, ra, role)
    if G is not None:
        diag(G)
        if MODE == 'fixed': fix_build(ra.p, G)
    return G
HGH.graft = graft


def fix_pose(rt, t):
    shot = rt.ep.shot_at(t).name
    busy = {(j[0].p.name, j[1]) for j in getattr(rt, '_hand_jobs', []) if j[4] not in ('relaxed', 'open')}
    for ra in rt.actors.values():
        p = ra.p
        for side in 'LR':
            if (p.name, side) in busy: continue
            sg = -1 if side == 'L' else 1
            for f, ang in RELAX.items():
                for j in (1, 2, 3): p.rot(f'finger{f}-{j}.{side}', (ang[j - 1], 0, 0))
            for j in (1, 2, 3):
                a = THUMB[j - 1]; p.rot(f'finger1-{j}.{side}', (a[0], a[1] * sg, a[2] * sg))
        bpy.context.view_layer.update()
        if shot.startswith('stand') or shot == 'hand_r':
            for side in 'LR':
                for it in range(2):
                    cur = toe_out(p, side)
                    if cur is None or abs(cur - TOE_OUT) < 1.5: break
                    pb = p.pb(f'foot.{side}'); M = pb.matrix.copy(); h = M.translation
                    d = math.radians(TOE_OUT - cur) * (1 if side == 'L' else -1)
                    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(d, 4, 'Z') @ Matrix.Translation(-h) @ M
                    bpy.context.view_layer.update()
                    if toe_out(p, side) is not None and abs(toe_out(p, side) - TOE_OUT) > abs(cur - TOE_OUT):   # wrong sign: flip
                        pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(-2 * d, 4, 'Z') @ Matrix.Translation(-h) @ pb.matrix
                        bpy.context.view_layer.update()


def local(p):
    return p.rig.matrix_world.inverted()


def toe_out(p, side):
    G = getattr(p, 'hg', None)
    if G is None: return None
    Mi = local(p); W = G.rig.matrix_world
    a = Mi @ (W @ G.rig.pose.bones[f'foot.{side}'].head); b = Mi @ (W @ G.rig.pose.bones[f'toe.{side}'].head)
    fs = fwd_sign(p); ls = left_sign(p)
    d = b - a; out = d.x * ls * (1 if side == 'L' else -1); fw = d.y * fs
    return math.degrees(math.atan2(out, fw))


def fwd_sign(p):
    G = p.hg; Mi = local(p); W = G.rig.matrix_world
    e = Mi @ (W @ G.rig.pose.bones['eyeball.L'].head); h = Mi @ (W @ G.rig.pose.bones['head'].head)
    return 1 if e.y > h.y else -1


def left_sign(p):
    G = p.hg; Mi = local(p); W = G.rig.matrix_world
    return 1 if (Mi @ (W @ G.rig.pose.bones['thigh.L'].head)).x > (Mi @ (W @ G.rig.pose.bones['thigh.R'].head)).x else -1


REAL = dict(src='ANSUR II (2012 US Army survey, Gordon et al. 2014) 50th percentile men, via NCSU Ergonomics Center summary table',
            stature_cm=175.5, biacromial=41.5 / 175.5, bideltoid=50.9 / 175.5, chest_depth=25.3 / 175.5, hand_len=19.3 / 175.5,
            foot_len=27.1 / 175.5, head_h='~0.13 (artists canon 1/7.5; not in ANSUR)')


def measure(rt, t):
    shot = rt.ep.shot_at(t).name
    if shot != 'stand_front': return
    for ra in rt.actors.values():
        p = ra.p; G = getattr(p, 'hg', None)
        if G is None: continue
        dg = bpy.context.evaluated_depsgraph_get(); Mi = np.array(local(p))
        def loc(w): return w @ Mi[:3, :3].T + Mi[:3, 3]
        B = loc(HGH._verts_world(G.body, dg)); fs = fwd_sign(p)
        W = G.rig.matrix_world; L_ = lambda b: np.array(local(p) @ (W @ G.rig.pose.bones[b].head))
        sz = max(L_('upper_arm.L')[2], L_('upper_arm.R')[2]); zmin, zmax = B[:, 2].min(), B[:, 2].max(); H = zmax - zmin
        cx = (L_('upper_arm.L')[0] + L_('upper_arm.R')[0]) / 2
        acro = B[(B[:, 2] > sz - 0.005) & (B[:, 2] < sz + 0.04) & (np.abs(B[:, 1] - L_('upper_arm.L')[1]) < 0.05)]
        delt = B[(B[:, 2] > sz - 0.10) & (B[:, 2] < sz - 0.02)]
        chest = B[(np.abs(B[:, 0] - cx) < 0.08) & (B[:, 2] > sz - 0.20) & (B[:, 2] < sz - 0.10)]
        prof = B[np.abs(B[:, 0] - cx) < 0.012]
        nk = prof[np.abs(prof[:, 2] - (sz + 0.07)) < 0.01]; yn = (nk[:, 1] * fs).max() if len(nk) else None
        chin = prof[(prof[:, 2] > sz + 0.03) & (prof[:, 1] * fs > yn + 0.03)] if yn is not None else prof[:0]
        side = left_sign(p)
        foot = B[(B[:, 2] < zmin + 0.10) & ((B[:, 0] - cx) * side > 0.02)]
        shoe = next((o for o in G.meshes if any(k in o.name.upper() for k in ('SHOE', 'SNEAKER'))), None)
        S = loc(HGH._verts_world(shoe, dg)) if shoe else None
        shoeL = S[(S[:, 0] - cx) * side > 0.02] if S is not None else None
        rw = G.rest_world
        hand = (rw['f_middle.03.R'][1] - rw['hand.R'][0]).length if 'f_middle.03.R' in rw else None
        m = dict(stature_cm=round(100 * H, 1), biacromial=round(float(np.ptp(acro[:, 0])) / H, 3) if len(acro) else None,
                 bideltoid=round(float(np.ptp(delt[:, 0])) / H, 3), chest_depth=round(float(np.ptp(chest[:, 1])) / H, 3),
                 hand_len=round(hand / H, 3) if hand else None, foot_len=round(float(np.ptp(foot[:, 1])) / H, 3) if len(foot) else None,
                 shoe_over_foot=round(float(np.ptp(shoeL[:, 1])) / float(np.ptp(foot[:, 1])), 3) if shoeL is not None and len(foot) else None,
                 head_h=round(float(zmax - chin[:, 2].min()) / H, 3) if len(chin) else None,
                 toe_out_deg={s: round(toe_out(p, s), 1) for s in 'LR'},
                 shoe_min_z_mm=round(1000 * float(S[:, 2].min()), 1) if S is not None else None)
        tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
        if tee is not None:
            T = loc(HGH._verts_world(tee, dg))
            bt = BVHTree.FromPolygons([V(x) for x in B], [list(pl.vertices) for pl in G.body.data.polygons])
            sel = T[(np.abs(T[:, 0] - cx) > 0.12) & (T[:, 2] > sz - 0.12) & (T[:, 2] < sz + 0.04)]
            d = [bt.find_nearest(V(x))[3] for x in sel]; d = [x for x in d if x is not None]
            pen = sum(1 for x in sel if (lambda q: q[0] is not None and (V(x) - q[0]).dot(q[1]) < 0)(bt.find_nearest(V(x))))
            m['tee_delt_standoff_mm'] = dict(median=round(1000 * float(np.median(d)), 1), p95=round(1000 * float(np.percentile(d, 95)), 1),
                                            max=round(1000 * float(np.max(d)), 1), inside_body=pen, n=len(sel))
            tw_ = float(np.ptp(T[(T[:, 2] > sz - 0.10) & (T[:, 2] < sz - 0.02)][:, 0])); m['tee_over_body_width'] = round(tw_ / float(np.ptp(delt[:, 0])), 3)
        log('meas', MODE, p.name, json.dumps(m)); log('meas real', json.dumps(REAL))


_upd = kwrun.Runtime.update
def update(self, t):
    r = _upd(self, t)
    if MODE == 'fixed': fix_pose(self, t)
    bpy.context.view_layer.update()
    try: measure(self, t)
    except Exception as e: log('meas failed', repr(e))
    return r
kwrun.Runtime.update = update

ep.run()
