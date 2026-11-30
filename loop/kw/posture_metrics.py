"""Rig-agnostic posture numbers from joint positions (test branch only). Pure numpy: used on mocap (HOLD/ACCAD) and on Ben.

J: dict of joint -> (3,) world position, z up, keys:
  pelvis spine_mid neck head  and per side s in 'LR': clav_s shoulder_s elbow_s wrist_s hip_s knee_s ankle_s toe_s
Person frame: up = +z, left = hip_L - hip_R (horizontal), fwd = left x up.
"""
import numpy as np

SEG = dict(lumbar=('pelvis', 'spine_mid'), thoracic=('spine_mid', 'neck'), neckhead=('neck', 'head'))
SSEG = dict(clav=('clav', 'shoulder'), upperarm=('shoulder', 'elbow'), forearm=('elbow', 'wrist'),
            thigh=('hip', 'knee'), shin=('knee', 'ankle'), foot=('ankle', 'toe'))


def frame(J):
    up = np.array([0., 0., 1.]); l = J['hip_L'] - J['hip_R']; l[2] = 0; l /= np.linalg.norm(l)
    f = np.cross(l, up); return f, l, up


def local_dirs(J):
    """unit segment directions in (fwd, left, up); right side mirrored onto the left (left comp negated)"""
    J = dict(J, pelvis=(J['hip_L'] + J['hip_R']) / 2)
    f, l, u = frame(J); B = np.stack([f, l, u])
    out = {}
    for k, (a, b) in SEG.items():
        d = B @ (J[b] - J[a]); out[k] = d / np.linalg.norm(d)
    for k, (a, b) in SSEG.items():
        for s in 'LR':
            d = B @ (J[f'{b}_{s}'] - J[f'{a}_{s}']); d /= np.linalg.norm(d)
            if s == 'R': d[1] = -d[1]
            out[f'{k}_{s}'] = d
    return out


def _ang(a, b, c):
    u, v = a - b, c - b; return float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


def metrics(J, stature=None):
    J = dict(J, pelvis=(J['hip_L'] + J['hip_R']) / 2)        # pelvis = mid hip joints on every rig (definitions differ)
    f, l, u = frame(J); B = np.stack([f, l, u]); P = {k: B @ v for k, v in J.items()}
    hw = abs(P['hip_L'][1] - P['hip_R'][1])
    st = stature or (P['head'][2] - min(P['ankle_L'][2], P['ankle_R'][2])) * 1.12   # head joint ~ 0.89 of stature above the ankles
    sag = lambda a, b: float(np.degrees(np.arctan2(P[b][0] - P[a][0], P[b][2] - P[a][2])))      # + = leaning forward
    m = {}
    m['stance_width_over_hipw'] = round(abs(P['ankle_L'][1] - P['ankle_R'][1]) / hw, 2)
    mid = (P['ankle_L'][1] + P['ankle_R'][1]) / 2; sw = max(1e-6, abs(P['ankle_L'][1] - P['ankle_R'][1]))
    m['weight_shift_pct'] = round(100 * abs(P['pelvis'][1] - mid) / sw, 1)
    m['pelvis_tilt_lat_deg'] = round(float(np.degrees(np.arctan2(abs(P['hip_L'][2] - P['hip_R'][2]), hw))), 1)
    m['shoulder_tilt_lat_deg'] = round(float(np.degrees(np.arctan2(abs(P['shoulder_L'][2] - P['shoulder_R'][2]), abs(P['shoulder_L'][1] - P['shoulder_R'][1])))), 1)
    m['knee_flex_deg'] = round(np.mean([180 - _ang(P[f'hip_{s}'], P[f'knee_{s}'], P[f'ankle_{s}']) for s in 'LR']), 1)
    m['lumbar_sag_deg'] = round(sag('pelvis', 'spine_mid'), 1); m['thoracic_sag_deg'] = round(sag('spine_mid', 'neck'), 1)
    m['s_curve_deg'] = round(m['thoracic_sag_deg'] - m['lumbar_sag_deg'], 1)
    m['trunk_sag_deg'] = round(sag('pelvis', 'neck'), 1); m['head_fwd_deg'] = round(sag('neck', 'head'), 1)
    m['ribcage_over_pelvis_cm'] = round(100 * 1.755 / st * (P['neck'][0] - P['pelvis'][0]), 1)
    ab, fl, el, wl = [], [], [], []
    for s, sg in (('L', 1), ('R', -1)):
        d = P[f'elbow_{s}'] - P[f'shoulder_{s}']
        ab.append(float(np.degrees(np.arctan2(sg * d[1], -d[2])))); fl.append(float(np.degrees(np.arctan2(d[0], -d[2]))))
        el.append(180 - _ang(P[f'shoulder_{s}'], P[f'elbow_{s}'], P[f'wrist_{s}']))
        wl.append(100 * 1.755 / st * sg * (P[f'wrist_{s}'][1] - P[f'hip_{s}'][1]))
    m['arm_abduct_deg'] = round(np.mean(ab), 1); m['arm_flex_deg'] = round(np.mean(fl), 1); m['elbow_flex_deg'] = round(np.mean(el), 1)
    m['wrist_out_of_hip_cm'] = round(np.mean(wl), 1)
    m['shin_fwd_deg'] = round(np.mean([float(np.degrees(np.arctan2(P[f'knee_{s}'][0] - P[f'ankle_{s}'][0], P[f'knee_{s}'][2] - P[f'ankle_{s}'][2]))) for s in 'LR']), 1)
    return m
