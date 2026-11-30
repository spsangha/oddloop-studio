"""Kinda Wild Films - FACE CAPTURE TEST round 2 on Ben (kindawild/face_capture/APPLY.md).  NEVER published; test branch.

    KW_HEADS=humgen blender -b -P ep_facecap2.py -- <outdir> 0 1

Shots: captured open-mouth laugh (Pexels 8152209 curves), yawn v2 (4867379 with the hand gap filled from 7592055),
then skin stills before / after (Random Walk (Skin) subsurface + a thin wet coat on lips, lower-lid waterline and inner
eye corners) at a face and a medium framing, plus a wet-mask debug still.  Every change is made in memory at load
time; the cast .blend is never saved.
"""
import sys, os, json, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kwkit as KW

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'facecap_ben2.json')))
SIGN = (1.0, 1.0, 1.0)       # round 1: kit (nod, turn, tilt) = (+pitch, +yaw, +roll)
CAL = 0.75
ep = KW.Episode('ep_facecap2', voice_lines=["Face capture test two."], duration=4.0 + 5.0 + 5 * CAL + 0.1)
ep.dev = True
ben = ep.person('Ben', 'civilian', 'eatmore-ben', gender='m', age='young', race='caucasian', hair='short02', tee='teal')
st = lambda **k: KW.pose('stand', at='stand', face=k.pop('face', 'calm'), **k)

SHOTS = []      # (name, t0, length, capture clip | None, skin mode)
def add(name, length, pose_, cam_, cap=None, skin='before'):
    t0 = sum(s[2] for s in SHOTS); SHOTS.append((name, t0, length, cap, skin))
    ep.shot(round(t0, 3), name, set='room', cast={ben: pose_}, cam=cam_)
face_cam = lambda: KW.cam.face(ben, side=0, push=0.0)
add('cap_laugh2', 4.0, st(face='neutral'), face_cam(), 'laugh2')
add('cap_yawn2', 5.0, st(face='neutral'), face_cam(), 'yawn2')
add('skin_before_face', CAL, st(face='calm'), KW.cam.face(ben, side=25, push=0.0), None, 'before')
add('skin_after_face', CAL, st(face='calm'), KW.cam.face(ben, side=25, push=0.0), None, 'after')
add('skin_before_med', CAL, st(face='calm'), KW.cam.medium(ben, side=20, push=0.0), None, 'before')
add('skin_after_med', CAL, st(face='calm'), KW.cam.medium(ben, side=20, push=0.0), None, 'after')
add('skin_mask', CAL, st(face='calm'), KW.cam.face(ben, side=25, push=0.0), None, 'mask')
MID = {s[0]: int(round((s[1] + s[2] / 2) * KW.FPS)) for s in SHOTS}

# ---- skin (ladder items 1 + 2) ----
SSS_RADIUS = (1.0, 0.35, 0.2)     # relative R/G/B mean free path (Blender skin default ratio, softened blue)
SSS_SCALE = 0.0025                # m: red 2.5 mm (HG default Burley 5 mm read waxy); HG cast is real scale
WET_COAT, WET_COAT_ROUGH, WET_ROUGH_CUT = 0.8, 0.06, 0.6


def _now():
    import bpy
    f = bpy.context.scene.frame_current; t = f / KW.FPS
    for name, t0, ln, cap, skin in SHOTS:
        if t0 <= t < t0 + ln: return name, int(round((t - t0) * KW.FPS)), cap, skin
    return None, 0, None, 'before'


def _smooth01(x, a, b):
    import numpy as np
    s = np.clip((x - a) / (b - a), 0, 1); return s * s * (3 - 2 * s)


def _wet_mask(G):
    """per-vertex 0..1 wet weight on HG_Body (rest shape): lips from the mouthRoll key deltas, lower-lid waterline and
    inner eye corners from the distance to the HG eyeballs."""
    import numpy as np
    body = G.body; me = body.data; kb = me.shape_keys.key_blocks if me.shape_keys else None
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    Wb = np.array(body.matrix_world); cw = co @ Wb[:3, :3].T + Wb[:3, 3]
    lips = np.zeros(n)
    if kb is not None:
        b0 = np.empty(n * 3); kb[0].data.foreach_get('co', b0); b0 = b0.reshape(-1, 3); dl = np.zeros(n)
        for k in ('mouthRollLower', 'mouthRollUpper'):
            if kb.get(k) is None: continue
            a = np.empty(n * 3); kb[k].data.foreach_get('co', a); dl += np.linalg.norm(a.reshape(-1, 3) - b0, axis=1)
        if dl.max() > 0: lips = _smooth01(dl / dl.max(), 0.5, 0.85)     # vermilion only (round-1 0.22 spread onto the skin)
    eyes = next((o for o in G.meshes if o.name.startswith('HG_Eyes')), None)
    lid = np.zeros(n); corner = np.zeros(n)
    if eyes is not None:
        ev = np.empty(len(eyes.data.vertices) * 3); eyes.data.vertices.foreach_get('co', ev); ev = ev.reshape(-1, 3)
        We = np.array(eyes.matrix_world); ew = ev @ We[:3, :3].T + We[:3, 3]
        mid = ew[:, 0].mean()
        for side in (ew[:, 0] < mid, ew[:, 0] >= mid):
            E = ew[side]; c = E.mean(0); dd = np.linalg.norm(E - c, axis=1)
            r = float(np.percentile(dd, 75))       # robust eyeball radius (max hit 16 mm: extra eye parts)
            print('Saved KWSKIN eye pct', [round(float(np.percentile(dd, q)) * 1000, 1) for q in (10, 50, 75, 90, 100)], flush=True)
            d = np.linalg.norm(cw - c, axis=1) - r
            front = cw[:, 1] < c[1]
            low = (cw[:, 2] < c[2] - 0.2 * r) & (cw[:, 2] > c[2] - 0.95 * r) & (abs(cw[:, 0] - c[0]) < 0.9 * r)
            lid = np.maximum(lid, (1 - _smooth01(d, 0.0010, 0.0022)) * low * front * (d > -0.002))
            medial = (abs(cw[:, 0] - mid) < abs(c[0] - mid) - 0.6 * r) & (abs(cw[:, 0] - mid) > abs(c[0] - mid) - 1.1 * r)
            band = abs(cw[:, 2] - c[2]) < 0.3 * r
            corner = np.maximum(corner, (1 - _smooth01(d, 0.0015, 0.003)) * medial * band * front * (d > -0.002))
            print('Saved KWSKIN near verts', int(((d < 0.002) & (d > -0.002) & front).sum()), flush=True)
            print(f'Saved KWSKIN eye r={r * 1000:.1f}mm c={tuple(round(float(x), 3) for x in c)}', flush=True)
    m = np.clip(np.maximum.reduce([0.6 * lips, lid, corner]), 0, 1)
    at = me.attributes.get('kw_wet') or me.attributes.new('kw_wet', 'FLOAT', 'POINT'); at.data.foreach_set('value', m.astype(np.float32))
    print(f'Saved KWSKIN wet verts lips {int((lips > 0.5).sum())} lid {int((lid > 0.5).sum())} corner {int((corner > 0.5).sum())}', flush=True)


def _skin_setup(G):
    import bpy
    _wet_mask(G); S = []
    for slot in G.body.material_slots:
        m = slot.material
        if m is None or not m.use_nodes: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
        print('Saved KWSKIN mat', m.name, 'principled' if b else 'none', ' '.join(sorted({n.bl_idname[10:] for n in nt.nodes}))[:400], flush=True)
        if b is None: continue
        ins = b.inputs
        orig = dict(method=b.subsurface_method, w=ins['Subsurface Weight'].default_value, rad=tuple(ins['Subsurface Radius'].default_value),
                    sc=ins['Subsurface Scale'].default_value, coat=ins['Coat Weight'].default_value)
        print('Saved KWSKIN orig', m.name, orig, 'linked', [i.name for i in ins if i.is_linked][:20], flush=True)
        A = nt.nodes.new('ShaderNodeAttribute'); A.attribute_name = 'kw_wet'; A.attribute_type = 'GEOMETRY'
        K = nt.nodes.new('ShaderNodeMath'); K.operation = 'MULTIPLY'; K.inputs[1].default_value = 0.0
        nt.links.new(A.outputs['Fac'], K.inputs[0])
        CW = nt.nodes.new('ShaderNodeMath'); CW.operation = 'MULTIPLY'; CW.inputs[1].default_value = WET_COAT
        nt.links.new(K.outputs[0], CW.inputs[0])
        if not ins['Coat Weight'].is_linked: nt.links.new(CW.outputs[0], ins['Coat Weight'])
        ins['Coat Roughness'].default_value = WET_COAT_ROUGH; ins['Coat IOR'].default_value = 1.33
        # base roughness x (1 - cut * wet)
        R1 = nt.nodes.new('ShaderNodeMath'); R1.operation = 'MULTIPLY_ADD'; R1.inputs[1].default_value = -WET_ROUGH_CUT; R1.inputs[2].default_value = 1.0
        nt.links.new(K.outputs[0], R1.inputs[0])
        R2 = nt.nodes.new('ShaderNodeMath'); R2.operation = 'MULTIPLY'
        rin = ins['Roughness']
        if rin.is_linked: nt.links.new(rin.links[0].from_socket, R2.inputs[0])
        else: R2.inputs[0].default_value = rin.default_value
        nt.links.new(R1.outputs[0], R2.inputs[1]); nt.links.new(R2.outputs[0], rin)
        S.append(dict(b=b, orig=orig, K=K, A=A, nt=nt, mat=m))
    return S


def _skin_mode(S, mode):
    for s in S:
        b, o, ins = s['b'], s['orig'], s['b'].inputs
        on = mode in ('after', 'mask')
        b.subsurface_method = 'RANDOM_WALK_SKIN' if on else o['method']
        ins['Subsurface Weight'].default_value = 1.0 if on else o['w']
        ins['Subsurface Radius'].default_value = SSS_RADIUS if on else o['rad']
        ins['Subsurface Scale'].default_value = SSS_SCALE if on else o['sc']
        if on: ins['Subsurface IOR'].default_value = 1.4; ins['Subsurface Anisotropy'].default_value = 0.8
        s['K'].inputs[1].default_value = 1.0 if on else 0.0
        em = ins.get('Emission Color'); es = ins.get('Emission Strength')
        if mode == 'mask' and em is not None and not em.is_linked:
            s['nt'].links.new(s['A'].outputs['Color'], em); es.default_value = 3.0
        elif mode != 'mask' and em is not None and em.is_linked and em.links[0].from_node is s['A']:
            s['nt'].links.remove(em.links[0]); es.default_value = 0.0


def _patch():
    import bpy
    import heads_hg as H, person as P
    face0, rot0 = H.Graft.face, P.Person.rot
    state = {'S': None, 'mode': None}

    def face(self, exprs):
        face0(self, exprs)
        name, i, cap, skin = _now()
        f_ = bpy.context.scene.frame_current
        if state.get('f') != f_:
            now_ = time.time()
            if state.get('f') is not None: print(f"Saved KWTIME frame {state['f']} {state['n']} {now_ - state['t']:.1f}s", flush=True)
            state.update(f=f_, t=now_, n=name)
        if state['S'] is None: state['S'] = _skin_setup(self)
        if skin != state['mode']: _skin_mode(state['S'], skin); state['mode'] = skin
        if not isinstance(cap, str): return
        c = D[cap]; i = min(i, c['n'] - 1)
        for ob in self.meshes:
            sk = ob.data.shape_keys
            if not sk: continue
            kb = sk.key_blocks
            for k, v in c['keys'].items():
                b = kb.get(k[i] if False else k)
                if b is None: continue
                v = v[i]
                if v > b.slider_max: b.slider_max = v
                b.value = v
        tg = getattr(self, 'v11_tongue', None)
        if tg is not None: tg.value = min(1.0, max(0.0, (c['keys']['jawOpen'][i] - 0.4) * 0.8))

    def rot(self, bone, deg, frame=None):
        name, i, cap, skin = _now()
        if isinstance(cap, str) and bone in ('head', 'neck02'):
            c = D[cap]; h = c['head'][min(i, c['n'] - 1)]; sh = 0.65 if bone == 'head' else 0.35
            deg = (deg[0] + SIGN[0] * h[0] * sh, deg[1] + SIGN[1] * h[1] * sh, deg[2] + SIGN[2] * h[2] * sh)
        return rot0(self, bone, deg, frame)

    H.Graft.face, P.Person.rot = face, rot
    T = {}
    bpy.app.handlers.render_pre.append(lambda sc, *_: T.__setitem__('t', time.time()))
    bpy.app.handlers.render_post.append(lambda sc, *_: print(f'Saved KWTIME frame {sc.frame_current} {_now()[0]} {time.time() - T.get("t", time.time()):.1f}s', flush=True))


if __name__ == '__main__' and '--mid' in sys.argv:
    print(json.dumps(MID)); sys.exit(0)
try:
    _patch()
except ImportError:
    pass
ep.run()
