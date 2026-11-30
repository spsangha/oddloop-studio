"""Motion sources for real_body.play_move (pure numpy, no bpy): HOLD BVH (third_party/hold, CC BY 4.0) and KinemiQ GLB
(third_party/kinemiq, CC0). Every clip becomes a Clip: per-frame joint positions in metres, z up, with the joint keys of
posture_metrics (pelvis spine_mid neck head, clav_s shoulder_s elbow_s wrist_s hip_s knee_s ankle_s toe_s, s in L/R),
plus planted-foot spans, hand-rest spans and still frames (standing / seated) found from the source itself.
"""
import os, io, gzip, json, struct, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
THIRD = os.path.join(ROOT, 'third_party')
KEYS = ['pelvis', 'spine_mid', 'neck', 'head'] + [f'{k}_{s}' for s in 'LR' for k in
                                                   ('clav', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'toe')]


# ---------------------------------------------------------------- BVH (HOLD)
def _bvh_parse(txt):
    toks = txt.split(); i = 1; joints = []; stack = []; cur = None
    while toks[i] != 'MOTION':
        t = toks[i]
        if t in ('ROOT', 'JOINT'):
            j = dict(name=toks[i + 1], parent=stack[-1] if stack else None, off=np.zeros(3), ch=[]); joints.append(j); cur = j; i += 2
        elif t == 'End': i += 8
        elif t == '{': stack.append(cur); i += 1
        elif t == '}': stack.pop(); cur = stack[-1] if stack else None; i += 1
        elif t == 'OFFSET': cur['off'] = np.array([float(x) for x in toks[i + 1:i + 4]]); i += 4
        elif t == 'CHANNELS': n = int(toks[i + 1]); cur['ch'] = toks[i + 2:i + 2 + n]; i += 2 + n
        else: i += 1
    nf = int(toks[i + 2]); ft = float(toks[i + 5]); nch = sum(len(j['ch']) for j in joints)
    data = np.array(toks[i + 6:i + 6 + nf * nch], dtype=float).reshape(nf, nch); return joints, data, ft


def _rotm(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); R = np.zeros(a.shape + (3, 3)); R[..., 0, 0] = R[..., 1, 1] = R[..., 2, 2] = 1
    k = 'XYZ'.index(ax); u, v = [(1, 2), (2, 0), (0, 1)][k]; R[..., u, u] = c; R[..., v, v] = c; R[..., u, v] = -s; R[..., v, u] = s; return R


def _bvh_fk(joints, data):
    F = len(data); col = 0; G = {}; P = {}
    for j in joints:
        pos = np.tile(j['off'], (F, 1)); R = np.tile(np.eye(3), (F, 1, 1))
        for ch in j['ch']:
            v = data[:, col]; col += 1
            if ch.endswith('position'): pos = pos.copy(); pos[:, 'XYZ'.index(ch[0])] = v
            else: R = R @ _rotm(ch[0], v)
        if j['parent'] is None: Gr, Gp = R, pos
        else: pr, pp = G[j['parent']['name']]; Gp = pp + np.einsum('fij,fj->fi', pr, pos); Gr = pr @ R
        G[j['name']] = (Gr, Gp); P[j['name']] = Gp
    return P


HOLD_MAP = dict(spine_mid='Spine2', neck='Neck', head='Head')
for _s, _S in (('L', 'Left'), ('R', 'Right')):
    HOLD_MAP.update({f'clav_{_s}': f'{_S}Shoulder', f'shoulder_{_s}': f'{_S}Arm', f'elbow_{_s}': f'{_S}ForeArm', f'wrist_{_s}': f'{_S}Hand',
                     f'hip_{_s}': f'{_S}UpLeg', f'knee_{_s}': f'{_S}Leg', f'ankle_{_s}': f'{_S}Foot', f'toe_{_s}': f'{_S}ToeBase'})


def load_bvh(path):
    op = gzip.open if path.endswith('.gz') else open
    jo, da, ft = _bvh_parse(op(path, 'rt').read()); P = _bvh_fk(jo, da)
    unit = 0.01 if np.nanmax(np.abs(P[jo[0]['name']])) > 50 else 1.0          # cm files -> m
    J = {k: P[v] * unit for k, v in HOLD_MAP.items()}
    return J, ft


# ---------------------------------------------------------------- glTF / GLB (KinemiQ, UE-mannequin names)
KQ_MAP = dict(spine_mid='spine_02', neck='neck_01', head='Head')
for _s, _x in (('L', 'l'), ('R', 'r')):
    KQ_MAP.update({f'clav_{_s}': f'clavicle_{_x}', f'shoulder_{_s}': f'upperarm_{_x}', f'elbow_{_s}': f'lowerarm_{_x}', f'wrist_{_s}': f'hand_{_x}',
                   f'hip_{_s}': f'thigh_{_x}', f'knee_{_s}': f'calf_{_x}', f'ankle_{_s}': f'foot_{_x}', f'toe_{_s}': f'ball_{_x}'})


def _q2m(q):
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    R = np.empty(q.shape[:-1] + (3, 3))
    R[..., 0, 0] = 1 - 2 * (y * y + z * z); R[..., 0, 1] = 2 * (x * y - z * w); R[..., 0, 2] = 2 * (x * z + y * w)
    R[..., 1, 0] = 2 * (x * y + z * w); R[..., 1, 1] = 1 - 2 * (x * x + z * z); R[..., 1, 2] = 2 * (y * z - x * w)
    R[..., 2, 0] = 2 * (x * z - y * w); R[..., 2, 1] = 2 * (y * z + x * w); R[..., 2, 2] = 1 - 2 * (x * x + y * y)
    return R


def _glb(b):
    L = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + L]); o = 20 + L
    bl = struct.unpack('<I', b[o:o + 4])[0]; BIN = b[o + 8:o + 8 + bl]; return J, BIN


def _acc(J, BIN, i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); assert a['componentType'] == 5126
    return np.frombuffer(BIN, dtype='<f4', count=a['count'] * n, offset=off).reshape(a['count'], n).astype(float)


def load_glb(src, fps=30.0):
    """src: path to .glb, or 'zip:<zip path>:<member>'. Samples the first animation at fps (linear/slerp-free nlerp)."""
    if src.startswith('zip:'):
        _, zp, mem = src.split(':', 2); b = zipfile.ZipFile(zp).read(mem)
    else: b = open(src, 'rb').read()
    J, BIN = _glb(b); nodes = J['nodes']; par = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): par[c] = i
    an = J['animations'][0]; T = max(_acc(J, BIN, s['input']).max() for s in an['samplers']); F = int(round(T * fps)) + 1; ts = np.arange(F) / fps
    loc = {i: np.tile(n.get('translation', [0, 0, 0]), (F, 1)).astype(float) for i, n in enumerate(nodes)}
    rot = {i: np.tile(n.get('rotation', [0, 0, 0, 1]), (F, 1)).astype(float) for i, n in enumerate(nodes)}
    scl = {i: np.tile(n.get('scale', [1, 1, 1]), (F, 1)).astype(float) for i, n in enumerate(nodes)}
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]; ti = _acc(J, BIN, s['input'])[:, 0]; v = _acc(J, BIN, s['output']); nd = ch['target']['node']
        if ch['target']['path'] == 'translation': loc[nd] = np.stack([np.interp(ts, ti, v[:, k]) for k in range(3)], 1)
        elif ch['target']['path'] == 'rotation':
            v = v.copy()
            for k in range(1, len(v)):
                if v[k] @ v[k - 1] < 0: v[k] = -v[k]
            q = np.stack([np.interp(ts, ti, v[:, k]) for k in range(4)], 1); rot[nd] = q / np.linalg.norm(q, axis=1)[:, None]
        elif ch['target']['path'] == 'scale': scl[nd] = np.stack([np.interp(ts, ti, v[:, k]) for k in range(3)], 1)
    Wm = {}
    def world(i):
        if i in Wm: return Wm[i]
        M = np.tile(np.eye(4), (F, 1, 1)); M[:, :3, :3] = _q2m(rot[i]) * scl[i][:, None, :]; M[:, :3, 3] = loc[i]
        if i in par: M = world(par[i]) @ M
        Wm[i] = M; return M
    idx = {n.get('name'): i for i, n in enumerate(nodes)}
    Yup = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)              # glTF y-up -> z-up
    out = {k: (world(idx[v])[:, :3, 3] @ Yup.T) for k, v in KQ_MAP.items()}
    return out, 1.0 / fps


# ---------------------------------------------------------------- Clip
class Clip:
    def __init__(self, src, kind=None, fps=None):
        kind = kind or ('glb' if '.glb' in src else 'bvh')
        J, dt = load_glb(src, fps or 30.0) if kind == 'glb' else load_bvh(src)
        J['pelvis'] = (J['hip_L'] + J['hip_R']) / 2
        self.J = J; self.dt = dt; self.n = len(J['pelvis']); self.src = src
        self.floor = float(min(J['ankle_L'][:, 2].min(), J['ankle_R'][:, 2].min()))     # ankle joint height when planted
        self._contacts()

    def at(self, h):
        """joints at a (fractional) source frame"""
        h = min(max(h, 0.0), self.n - 1.0); a = int(np.floor(h)); b = min(a + 1, self.n - 1); w = h - a
        return {k: v[a] * (1 - w) + v[b] * w for k, v in self.J.items()}

    def spd(self, k, h, w=3):
        a = self.J[k][max(0, h - w)]; b = self.J[k][min(self.n - 1, h + w)]; return float(np.linalg.norm(b - a) / (2 * w * self.dt))

    def _runs(self, S, mn):
        out = []; cur = []
        for h in range(self.n):
            if h in S: cur.append(h)
            else:
                if len(cur) >= mn: out.append((cur[0], cur[-1]))
                cur = []
        if len(cur) >= mn: out.append((cur[0], cur[-1]))
        return out

    def _contacts(self):
        mn = max(3, int(0.15 / self.dt)); J = self.J
        self.plant = {s: self._runs({h for h in range(self.n) if self.spd(f'ankle_{s}', h) < 0.14 and J[f'ankle_{s}'][h, 2] < self.floor + 0.05}, mn) for s in 'LR'}
        self.rest = {s: self._runs({h for h in range(self.n) if np.linalg.norm(J[f'wrist_{s}'][h] - J[f'knee_{s}'][h]) < 0.24 and self.spd(f'wrist_{s}', h) < 0.18}, mn) for s in 'LR'}
        pz = J['pelvis'][:, 2]; self.stand_z = float(np.percentile(pz, 95)); self.sit_z = float(np.percentile(pz, 5))
        still = {h for h in range(self.n) if J['wrist_L'][h, 2] < J['shoulder_L'][h, 2] - 0.2 and J['wrist_R'][h, 2] < J['shoulder_R'][h, 2] - 0.2 and self.spd('pelvis', h, 5) < 0.04 and self.spd('wrist_L', h, 5) < 0.08 and self.spd('wrist_R', h, 5) < 0.08}
        self.stills_stand = self._runs({h for h in still if pz[h] > self.stand_z - 0.04}, mn)
        self.stills_sit = self._runs({h for h in still if pz[h] < self.sit_z + 0.04 and self.stand_z - self.sit_z > 0.25}, mn)

    def sit_weight(self, h):
        """0 standing .. 1 seated, from the source pelvis height"""
        if self.stand_z - self.sit_z < 0.25: return 0.0
        z = self.at(h)['pelvis'][2]; w = min(1.0, max(0.0, (self.stand_z - z) / (self.stand_z - self.sit_z))); return w * w * (3 - 2 * w)

    def summary(self):
        return dict(src=os.path.basename(self.src), frames=self.n, fps=round(1 / self.dt, 2), plant=self.plant, rest=self.rest,
                    stills_stand=self.stills_stand, stills_sit=self.stills_sit, stand_z=round(self.stand_z, 3), sit_z=round(self.sit_z, 3))


def wt(spans, h, ramp):
    """1 inside a span, linear ramps of `ramp` frames either side; returns (w, span start)"""
    for a, b in spans:
        if a <= h <= b: return 1.0, a
        if a - ramp <= h < a: return (h - a + ramp) / ramp, a
        if b < h <= b + ramp: return 1.0 - (h - b) / ramp, a
    return 0.0, None


def hold(name): return os.path.join(THIRD, 'hold', 'bvh', name if name.endswith('.gz') else name + '.bvh.gz')
def kinemiq(name): return 'zip:' + os.path.join(THIRD, 'kinemiq', 'KinemIQ_Free_Animations_CC0_GLB.zip') + ':GLB/' + (name if name.endswith('.glb') else name + '.glb')
