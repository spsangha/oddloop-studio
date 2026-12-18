"""Body check scoring (18 Dec 2026): reads <Name>_hg.json (hg_bodycheck.py) and <Name>_kit.json (ep_bodycheck.py),
writes <Name>_rows.json: [part, PASS/FAIL, ours, HG/real value, rule, severity, kind (position|build|fit), mark].
    python3 bodycheck_report.py <dir> <Name> [real.json]"""
import json, sys, os, math
D, NAME = sys.argv[1], sys.argv[2]
REAL = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'loop', 'kw', '_rt', 'posture_real.json')))
A = json.load(open(os.path.join(D, f'{NAME}_hg.json'))); K = json.load(open(os.path.join(D, f'{NAME}_kit.json'))) if os.path.isfile(os.path.join(D, f'{NAME}_kit.json')) else {}
rows = []
def row(part, ok, ours, ref, rule, sev=0.0, kind='position', mark=None, area='A'):
    rows.append(dict(area=area, part=part, result='PASS' if ok else 'FAIL', ours=ours, ref=ref, rule=rule, severity=round(float(sev), 2), kind=kind, mark=mark))

O, H = A['ours'], A['hg']
# ---------------- A1 rest bones by region
REG = [('spine / neck / head bones', ('spine', 'neck', 'head'), 'head'), ('eye bones', ('eyeball',), 'b_eyeball.L'), ('shoulder bones', ('shoulder.',), 'clav_L'),
       ('arm bones', ('upper_arm', 'forearm'), 'elbow_L'), ('hand + palm bones', ('hand.', 'palm.'), 'wrist_L'), ('finger bones', ('f_', 'thumb'), 'hand_L'),
       ('leg bones', ('thigh', 'shin'), 'knee_L'), ('foot bones', ('foot', 'toe', 'heel'), 'ankle_L'), ('breast bones', ('breast',), None)]
def dist(a, b): return math.dist(a, b)
for nm, pre, mk in REG:
    ds = []
    for b, v in O['bones'].items():
        if not b.startswith(pre) or b not in H['bones'] or b.startswith(('eyeball_lookat',)): continue
        ds.append((max(dist(v['h'], H['bones'][b]['h']), dist(v['t'], H['bones'][b]['t'])), b))
    if not ds: continue
    m, b = max(ds); row(f'rest {nm} (max head/tail shift)', m <= 0.5, f'{m:.2f} cm ({b})', '0 cm (HG preset)', '<= 0.5 cm', m / 0.5, 'position', mk)
# ---------------- A2 proportions
PN = dict(height='height', shoulder_width='shoulder width', upper_arm_L='upper arm L', upper_arm_R='upper arm R', forearm_L='forearm L', forearm_R='forearm R',
          hand_L='hand L', hand_R='hand R', thigh_L='thigh L', thigh_R='thigh R', shin_L='lower leg L', shin_R='lower leg R', foot_L='foot L', foot_R='foot R',
          neck='neck length', head_height='head height', head_width='head width', head_depth='head depth', hip_width='hip width', torso='torso (spine-neck)')
PM_ = dict(height='head', shoulder_width='shoulder_L', upper_arm_L='elbow_L', upper_arm_R='elbow_R', forearm_L='wrist_L', forearm_R='wrist_R', hand_L='hand_L', hand_R='hand_R',
           thigh_L='knee_L', thigh_R='knee_R', shin_L='ankle_L', shin_R='ankle_R', foot_L='toe_L', foot_R='toe_R', neck='neck', head_height='head', head_width='head', head_depth='head', hip_width='hip_L', torso='spine_mid')
for k, lab in PN.items():
    a, b = O['prop_cm'].get(k), H['prop_cm'].get(k)
    if a is None or b is None: continue
    tol = max(0.5, 0.01 * b); d = a - b
    row(f'proportion: {lab}', abs(d) <= tol, f'{a:.1f} cm', f'{b:.1f} cm', f'|diff| <= {tol:.1f} cm', abs(d) / tol, 'build', PM_.get(k))
# ---------------- A3 skin shape per region (all HG sliders / shape keys baked in the skin)
for reg, s in (A.get('skin_diff_mm') or {}).items():
    if not isinstance(s, dict): continue
    ok = s['p95'] <= 2.0
    row(f'skin shape {reg} (rest, vs preset)', ok, f"p95 {s['p95']} mm, max {s['max']} mm", '0 mm', 'p95 <= 2 mm', s['p95'] / 2.0, 'build',
        dict(head='head', torso='spine_mid', arms='elbow_L', hands='hand_L', legs='knee_L', feet='ankle_L').get(reg))
# ---------------- A4 HG slider values
ov, hv = O.get('hg_values', {}), H.get('hg_values', {})
PLANNED = {'age'}
for k in sorted(set(ov) | set(hv)):
    a, b = ov.get(k), hv.get(k)
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)): continue
    if abs(a - b) > 0.01:
        row(f'HG slider {k}', k in PLANNED, a, b, 'same as preset (age = planned cast age)', abs(a - b) / max(0.05, abs(b) or 0.05), 'build', 'head' if k.startswith('face') else 'spine_mid')
osk, hsk = O.get('shape_keys', {}), H.get('shape_keys', {})
for k in sorted(set(osk) | set(hsk)):
    a, b = osk.get(k, 0.0), hsk.get(k, 0.0)
    if abs(a - b) > 0.01 and not k.startswith(('LIVE_KEY', 'expr_', 'cor_')):
        row(f'body shape key {k}', False, a, b, 'same as preset', abs(a - b) / 0.05, 'build', 'spine_mid')
# ---------------- A5 eyes / teeth vs head bone (rest)
for p, v in O.get('parts_rest_cm', {}).items():
    w = H.get('parts_rest_cm', {}).get(p)
    if w is None: continue
    d = dist(v, w); row(f'{p} position vs head bone (rest)', d <= 0.1, f'{10 * d:.1f} mm off', '0 mm', '<= 1 mm', d / 0.1, 'position', 'b_head')
# ---------------- A6 clothes / shoes on the body (rest), vs HG dressing the same outfit
HC = (A.get('hg_same_outfit') or {}).get('rest_clothes') or {}
def cl_rows(tag, ours, ref, area, kindmark='spine_mid'):
    for g, c in ours.items():
        rr = ref.get(g) or next((v for k, v in ref.items() if k.split('_')[0:3] == g.split('_')[0:3]), None)
        if rr is None: continue
        mk = 'ankle_L' if c['kind'] == 'shoe' else ('knee_L' if any(x in g.lower() for x in ('jean', 'pant', 'trouser', 'skirt', 'short')) else kindmark)
        for key, lab, tol in (('skin_through_pct', 'skin poking through', 5.0), ('cloth_under_skin_pct', 'garment inside the skin', 1.0)):
            a, b = c.get(key) or 0.0, rr.get(key) or 0.0
            row(f'{tag}{g}: {lab}', a <= b + tol, f'{a:.2f} % (max {c.get(key.replace("pct", "max_mm"))} mm)', f'{b:.2f} % (max {rr.get(key.replace("pct", "max_mm"))} mm)',
                f'<= HG + {tol} pp', (a - b) / tol if a > b else 0, 'fit', mk, area)
        a, b = c.get('gap_med_mm'), rr.get('gap_med_mm')
        if a is not None and b is not None:
            row(f'{tag}{g}: median gap to skin', abs(a - b) <= 3, f'{a} mm', f'{b} mm', '|diff| <= 3 mm', abs(a - b) / 3, 'fit', mk, area)
cl_rows('rest ', O.get('clothes_rest', {}), HC, 'A')
# shoes on the floor (IA pose, floor z = 0)
for s in 'LR':
    a, b = (O['ia']['feet'] or {}).get(s), (H['ia']['feet'] or {}).get(s)
    if a and b:
        row(f'IA pose foot {s}: sole to floor', abs(a['sole_gap_mm'] - b['sole_gap_mm']) <= 5, f"{a['sole_gap_mm']} mm", f"{b['sole_gap_mm']} mm", '|diff| <= 5 mm',
            abs(a['sole_gap_mm'] - b['sole_gap_mm']) / 5, 'position', f'ankle_{s}')
# ---------------- A7 graft / kit follow: bone stretch and eyes/teeth in the kit stand vs the saved slot
ks = K.get('stand') or {}
if ks and 'bone_len_cm' in ks:
    sc = (ks.get('extra') or {}).get('scale') or ks.get('rig_scale') or 1.0     # kit: the global fit scale lives in the fit pose (heads_hg G.scale)
    REST = {b: math.dist(v['h'], v['t']) for b, v in O['bones'].items()}
    for nm, pre, mk in REG:
        rs = [(abs(ks['bone_len_cm'][b] / (REST[b] * sc) - 1) * 100, b, (ks['bone_len_cm'][b] / (REST[b] * sc) - 1) * 100) for b in ks['bone_len_cm'] if b.startswith(pre) and REST.get(b, 0) > 0.3]
        if not rs: continue
        m, b, sg = max(rs)
        ob = b[:-1] + ('L' if b.endswith('R') else 'R'); oth = next((x for x in rs if x[1] == ob), None)
        if oth and abs(oth[2] - sg) < 0.5: b = b[:-2] + ' both sides'
        mk = mk[:-1] + 'R' if mk and b.endswith('.R') and 'both' not in b and mk.endswith('_L') else mk
        row(f'kit graft: {nm} length change', m <= 2.0, f'{sg:+.1f} % ({b})', '0 % (slot rest x graft scale)', '<= 2 %', m / 2.0, 'position', mk)
    for p, v in (ks.get('parts_head_cm') or {}).items():
        w = O.get('parts_rest_cm', {}).get(p)
        if w is None: continue
        d = dist([x / sc for x in v], w)
        row(f'kit graft: {p} vs head bone', d <= 0.15, f'{10 * d:.1f} mm off', '0 mm (slot)', '<= 1.5 mm', d / 0.15, 'position', 'b_head')
# ---------------- B poses in our shots: real-human ranges (HOLD + ACCAD) and HG's own matching pose
FLOOR = dict(deg=5.0, cm=3.0, pct=10.0, ratio=0.3)
def tol_of(k, sd):
    u = 'cm' if k.endswith('_cm') else ('ratio' if 'over' in k else ('pct' if 'pct' in k else 'deg')); return max(2 * sd, FLOOR[u])
HGP = A.get('hg_poses', {})
REALK = {'stand': 'stand', 'hand_cup': 'stand', 'sit_desk': 'sit'}
SKIP = {'hand_cup': ('arm_', 'elbow_', 'wrist_'), 'sit_desk': ('arm_', 'elbow_', 'wrist_', 'stance', 'weight', 'shin', 'knee')}   # arms on the desk / a held cup: not a free hang
MK = dict(shoulder='shoulder_L', knee='knee_L', lumbar='spine_mid', thoracic='spine_mid', s_curve='spine_mid', trunk='spine_mid', head='b_head', ribcage='spine_mid',
          arm='elbow_L', elbow='elbow_L', wrist='wrist_L', shin='knee_L', stance='ankle_L', weight='hip_L', pelvis='hip_L', hip='hip_L')
for shot in ('stand', 'sit_desk', 'hand_cup'):
    k = K.get(shot)
    if not k or 'posture' not in k: row(f'{shot}: kit measurement', False, (k or {}).get('error', 'missing'), '', 'measured', 9, 'position', None, 'B'); continue
    P = k['posture']; hp = (HGP.get(shot) or {}).get('posture', {}); RM = REAL[REALK[shot]]
    for m, mu in RM['mean'].items():
        if m not in P or any(m.startswith(x) for x in SKIP.get(shot, ())): continue
        t = tol_of(m, RM['sd'].get(m, 0)); d = P[m] - mu; hv = hp.get(m)
        if hv is not None and abs(hv - mu) > t and abs(d) > t:
            # HG's own matching pose is outside the real range too: the metric's zero differs on the HG skeleton
            # (posture_real.json was measured on SMPL/MakeHuman joints), so judge against HG's pose instead
            d = P[m] - hv
            row(f'{shot}: {m}', abs(d) <= t, P[m], f'HG {hv} +/- {t:.1f} (real {mu}; HG skeleton offset)', 'HG matching pose', abs(d) / t, 'position', MK.get(m.split('_')[0]), 'B')
        else:
            row(f'{shot}: {m}', abs(d) <= t, P[m], f'real {mu} +/- {t:.1f}; HG {hv}', 'real-human range', abs(d) / t, 'position', MK.get(m.split('_')[0]), 'B')
    lim = [('shoulder_level_cm', 2.0, 'shoulder_L'), ('head_tilt_lat_deg', 8.0, 'b_head')]
    if shot == 'stand': lim += [(f'hip_angle_deg_{s}', None, f'hip_{s}') for s in 'LR']
    for m, lm, mk in lim:
        if m not in P: continue
        if lm is None:
            ok = 160 <= P[m] <= 190; row(f'{shot}: {m}', ok, P[m], f'160-190 (straight stand); HG {hp.get(m)}', 'human stand', 0 if ok else min(abs(P[m] - 160), abs(P[m] - 190)) / 10, 'position', mk, 'B')
        else: row(f'{shot}: {m}', abs(P[m]) <= lm, P[m], f'<= {lm}; HG {hp.get(m)}', 'human range', abs(P[m]) / lm, 'position', mk, 'B')
    if shot == 'sit_desk':
        for s in 'LR':
            for m, lo, hi in ((f'hip_angle_deg_{s}', 80, 125), (f'knee_angle_deg_{s}', 70, 130)):
                if m in P:
                    ok = lo <= P[m] <= hi; row(f'{shot}: {m}', ok, P[m], f'{lo}-{hi} (seated); HG {hp.get(m)}', 'human seated range', 0 if ok else min(abs(P[m] - lo), abs(P[m] - hi)) / 10, 'position', f'hip_{s}' if 'hip' in m else f'knee_{s}', 'B')
    for s in 'LR':
        hh = (k.get('hands') or {}).get(s) or {}; hr = ((HGP.get(shot) or {}).get('hands') or {}).get(s) or {}
        for m, lm in (('wrist_twist_deg', 20), ('wrist_flex_deg', 70 if shot != 'stand' else 30), ('wrist_dev_deg', 30)):
            if hh.get(m) is None: continue
            row(f'{shot}: {m.replace("_deg", "")} {s}', abs(hh[m]) <= lm, hh[m], f'|x| <= {lm}; HG {hr.get(m)}', 'human wrist range', abs(hh[m]) / lm, 'position', f'wrist_{s}', 'B')
        if hh.get('finger_spread_deg') is not None:
            v = hh['finger_spread_deg']; ok = 3 <= v <= 40
            row(f'{shot}: finger spread {s} (index-pinky)', ok, v, f'3-40; HG {hr.get("finger_spread_deg")}', 'relaxed hand', 0 if ok else min(abs(v - 3), abs(v - 40)) / 10, 'position', f'hand_{s}', 'B')
        at = (k.get('arms_torso') or {}).get(s) if isinstance(k.get('arms_torso'), dict) else None
        if at and 'arm_in_torso_verts' in at:
            ha = (((HGP.get(shot) or {}).get('arms_torso') or {}).get(s) or {})
            hvv, hmm = ha.get('arm_in_torso_verts', 0), ha.get('arm_in_torso_max_mm', 0.0)   # HG's own pose: armpit skin already overlaps the torso shell
            ok = at['arm_in_torso_verts'] <= hvv + 20 and at['arm_in_torso_max_mm'] <= hmm + 10
            row(f'{shot}: arm {s} inside the torso', ok, f"{at['arm_in_torso_verts']} verts, max {at['arm_in_torso_max_mm']} mm", f'HG {hvv} verts, max {hmm} mm', '<= HG + 20 verts and + 10 mm',
                0 if ok else max((at['arm_in_torso_verts'] - hvv) / 20, (at['arm_in_torso_max_mm'] - hmm) / 10), 'position', f'elbow_{s}', 'B')
            if shot == 'stand' and at.get('elbow_to_torso_cm') is not None:
                v = at['elbow_to_torso_cm']; hv_ = (((HGP.get(shot) or {}).get('arms_torso') or {}).get(s) or {}).get('elbow_to_torso_cm')
                ok = 0.5 <= v <= 12; row(f'{shot}: elbow {s} side gap to torso', ok, f'{v} cm', f'0.5-12 cm; HG {hv_} cm', 'relaxed arm hang', 0 if ok else min(abs(v - 0.5), abs(v - 12)) / 2, 'position', f'elbow_{s}', 'B')
        ft = (k.get('feet') or {}).get(s)
        if ft and shot != 'sit_desk' or (ft and shot == 'sit_desk' and ft.get('sole_gap_mm') is not None and abs(ft['sole_gap_mm']) < 60):
            for m, lm in (('pitch_deg', 5), ('roll_deg', 5)):
                row(f'{shot}: foot {s} {m.replace("_deg", "")} on the floor', abs(ft[m]) <= lm, ft[m], f'|x| <= {lm}', 'foot flat', abs(ft[m]) / lm, 'position', f'ankle_{s}', 'B')
            if ft.get('sole_gap_mm') is not None:
                v = ft['sole_gap_mm']; row(f'{shot}: foot {s} sole to floor', -5 <= v <= 5, f'{v} mm', '-5..+5 mm', 'on the floor', abs(v) / 5, 'position', f'ankle_{s}', 'B')
    for pn, pc in ((k.get('props') or {}).items() if isinstance(k.get('props'), dict) else []):
        if not isinstance(pc, dict) or 'skin_in_prop_verts' not in pc: continue
        if 'hole' in pn.lower(): continue      # flat decal disc (cup lid sip hole): no inside, signed test meaningless
        row(f'{shot}: hand R inside prop {pn}', pc['skin_in_prop_max_mm'] <= 2, f"{pc['skin_in_prop_verts']} verts, max {pc['skin_in_prop_max_mm']} mm", '<= 2 mm', 'no penetration', pc['skin_in_prop_max_mm'] / 2, 'position', 'hand_R', 'B')
    cl_rows(f'{shot}: ', k.get('clothes') or {}, (HGP.get(shot) or {}).get('clothes') or {}, 'B')
json.dump(rows, open(os.path.join(D, f'{NAME}_rows.json'), 'w'), indent=1)
f = [x for x in rows if x['result'] == 'FAIL']; print(NAME, len(rows), 'rows', len(f), 'FAIL')
for x in sorted(f, key=lambda x: (x['kind'] != 'position', -x['severity']))[:15]: print('  FAIL', x['part'], '|', x['ours'], '| ref', x['ref'])
