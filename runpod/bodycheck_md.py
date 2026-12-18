"""Write runpod/CHAR_BODY_CHECK_2026-12-18.md and add every FAIL to the MASTER CHECKLIST in CHAR_DAILY_LOG.md
(one part on one character per row, B1a, B1b, ... position / movement first, then by size).
    python3 bodycheck_md.py <dir> <CHAR_BODY_CHECK.md out> <CHAR_DAILY_LOG.md in/out> Name1 Name2 ..."""
import json, os, re, sys

D, MD, LOG, NAMES = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
SHEET = '/home/user/workspace/kindawild/char_fix/2026-12-18_bodycheck/KW_{}_bodycheck_2026-12-18.jpg'
SHOTS = ('stand', 'sit_desk', 'hand_cup')
NICE = {'wrist_twist': 'wrist twist (deg)', 'wrist_flex': 'wrist bend (deg)', 'wrist_dev': 'wrist side bend (deg)', 'lumbar_sag_deg': 'lower-back curve (deg)',
        'thoracic_sag_deg': 'upper-back curve (deg)', 's_curve_deg': 'spine S-curve (deg)', 'trunk_sag_deg': 'trunk lean (deg)', 'head_fwd_deg': 'head forward (deg)',
        'ribcage_over_pelvis_cm': 'ribcage over pelvis (cm)', 'stance_width_over_hipw': 'stance width / hip width', 'shin_fwd_deg': 'shin forward lean (deg)',
        'shoulder_tilt_lat_deg': 'shoulder tilt (deg)', 'shoulder_level_cm': 'shoulder level (cm)', 'head_tilt_lat_deg': 'head side tilt (deg)',
        'knee_flex_deg': 'knee bend (deg)', 'arm_abduct_deg': 'arm out from body (deg)', 'elbow_flex_deg': 'elbow bend (deg)', 'pelvis_tilt_lat_deg': 'pelvis tilt (deg)',
        'weight_shift_pct': 'weight shift (%)', 'arm_flex_deg': 'arm forward (deg)', 'wrist_out_of_hip_cm': 'wrist out from hip (cm)'}
SIDE = {'L': 'left', 'R': 'right'}


def nice(part):
    p = part
    m = re.match(r'(wrist_twist|wrist_flex|wrist_dev) ([LR])$', p)
    if m: return f'{SIDE[m.group(2)]} {NICE[m.group(1)]}'
    m = re.match(r'(hip|knee)_angle_deg_([LR])$', p)
    if m: return f'{SIDE[m.group(2)]} {m.group(1)} angle (deg)'
    m = re.match(r'(arm|foot|elbow|finger spread) ([LR]) (.*)$', p)
    if m: return f'{SIDE[m.group(2)]} {m.group(1)} {m.group(3)}'
    m = re.match(r'(IA pose foot|hand) ([LR])(.*)$', p)
    if m: return f'{m.group(1).replace("IA pose ", "rest-pose ")} {SIDE[m.group(2)]}{m.group(3)}'
    return NICE.get(p, p)


allrows = {}
for n in NAMES:
    f = os.path.join(D, f'{n}_rows.json')
    allrows[n] = json.load(open(f)) if os.path.isfile(f) else None

# ---------------- CHAR_BODY_CHECK md
L = ['# Character body check vs Human Generator - 18 Dec 2026', '',
     'Owner 18 Dec 19:17 HKT: "Check the character body parts all positioned well like human gen?" Free sandbox check (no RunPod, US$0). '
     'Measure and rank only; nothing was changed.', '',
     '## Method', '',
     '- OURS = the saved cast slot from kw-assets tag `hg-18dec` (`humgen/cast/<slot>.blend`). HG = the untouched Human Generator preset the slot came from, '
     'built fresh with `Human.from_preset` on the same HG base (sandbox HG content), age set to the cast age, IA pose. Same HG dressed in OUR outfit + shoes = clothes reference.',
     '- A (rest pose / build): rest bone head/tail positions per region (cm), body proportions, HG shape-key / slider values, skin geometry difference per region (mm), '
     'eyes / teeth vs the head bone, clothes on the body vs HG dressing the same outfit, shoe soles on the floor. '
     'Plus the kit graft: bone length in our kit stand vs slot rest x graft scale (MakeHuman kit follow + CHILD_OF follow), eyes / teeth in the kit.',
     '- B (in our shots): the real kit (`loop/kw/ep_bodycheck.py`, KW_HEADS=humgen) with three Short poses - stand (street), sit at a desk, right hand gripping a cup. '
     'Posture metrics (`loop/kw/posture_metrics.py`) vs real-human ranges (HOLD + ACCAD, `loop/kw/_rt/posture_real.json`, mean +/- max(2 sd, 5 deg / 3 cm / 0.3)); '
     'where HG\'s own matching library pose (Base IA Pose / HG_sitting_straight / HG_standing_talking_on_phone) is itself outside that range the metric zero differs on the HG skeleton, '
     'so ours is judged against HG\'s pose instead (marked "HG skeleton offset"). Wrist twist <= 20 deg, bend <= 30 deg standing (70 otherwise), side bend <= 30 deg; '
     'finger spread 3-40 deg; arm skin inside the torso <= HG\'s own pose + 20 verts and + 10 mm; feet pitch / roll <= 5 deg, sole -5..+5 mm on the floor; '
     'hand skin inside a prop <= 2 mm; clothes: garment inside the skin <= HG + 1 pp, skin poking through <= HG + 5 pp, median gap within 3 mm.',
     '- Wrist twist = hand-bone twist about the forearm axis vs the rest pose (HG skin on the forearm does not twist with the hand, so a large value = candy-wrapper wrist).',
     '- Scripts: `runpod/hg_bodycheck.py`, `runpod/bodycheck_lib.py`, `runpod/bodycheck_report.py`, `runpod/bodycheck_sheet.py`, `runpod/bodycheck_md.py`, `loop/kw/ep_bodycheck.py`.', '']
summary = []
for n in NAMES:
    R = allrows[n]
    L += [f'## {n}', '']
    if R is None:
        L += ['Not measured (run failed, see the note below).', '']; continue
    nf = sum(x['result'] == 'FAIL' for x in R); summary.append((n, len(R), nf))
    hj = next((json.load(open(f)) for f in (os.path.join(D, f'{n}_hg.json'), os.path.join(D, f'{n}_hg_f2.json')) if os.path.isfile(f)), {})
    miss = [v for k, v in (hj.get('hg_same_outfit') or {}).items() if k.endswith('_missing') and v]
    note = (' HG same-outfit reference unavailable for ' + ', '.join(f'`{m}`' for m in miss) + ' (not in the sandbox HG content), so those clothes / shoe fit rows are not scored.') if miss else ''
    L += [f'{len(R)} checks, {len(R) - nf} PASS, {nf} FAIL. Sheet: `{SHEET.format(n)}`.' + note, '',
          '| area | part | result | ours | HG / real value | rule |', '|---|---|---|---|---|---|']
    for x in sorted(R, key=lambda x: (x['area'], x['result'] != 'FAIL', x['kind'] != 'position', -x['severity'])):
        L.append(f"| {x['area']} | {x['part']} | {x['result']} | {x['ours']} | {x['ref']} | {x['rule']} |".replace('\n', ' '))
    L.append('')
L[L.index('## Method')-1:L.index('## Method')-1] = ['', '## Summary', '', '| character | checks | FAIL |', '|---|---|---|'] + [f'| {a} | {b} | {c} |' for a, b, c in summary]
open(MD, 'w').write('\n'.join(L) + '\n')

# ---------------- MASTER CHECKLIST rows: one part on one character per row (shots merged, worst kept)
items = {}
for n in NAMES:
    for x in allrows[n] or []:
        if x['result'] != 'FAIL': continue
        part = x['part']; shot = None
        for s in SHOTS:
            if part.startswith(s + ': '): shot, part = s, part[len(s) + 2:]
        k = (n, part)
        it = items.setdefault(k, dict(n=n, part=part, kind=x['kind'], worst=x, shots=[]))
        it['shots'].append((shot, x['ours']))
        if x['severity'] > it['worst']['severity']: it['worst'] = x
# graft rows measured identical on both sides -> one row per side (one part on one character per row)
for k in [k for k, it in items.items() if 'both sides' in str(it['worst']['ours'])]:
    it = items.pop(k)
    for sd in ('left', 'right'):
        w = dict(it['worst']); w['ours'] = str(w['ours']).replace('both sides', sd[0].upper())
        items[(k[0], k[1] + ' ' + sd)] = dict(it, part=it['part'].replace('kit graft: ', f'kit graft: {sd} '), worst=w)
order = sorted(items.values(), key=lambda it: (it['kind'] != 'position', -it['worst']['severity'], it['n'], it['part']))
def label(i):
    s = ''
    i += 1
    while i: i, r = divmod(i - 1, 26); s = chr(97 + r) + s
    return s
new = []
for i, it in enumerate(order):
    w = it['worst']; where = ', '.join(f'{s or "rest"} {v}' for s, v in it['shots']) if len(it['shots']) > 1 else (it['shots'][0][0] or 'rest/kit')
    new.append(f"| B1{label(i)} | {it['n']} {nice(it['part'])}: {w['ours']} vs {w['ref']} ({w['rule']}; {where}). CHAR_BODY_CHECK_2026-12-18 | open |")
T = open(LOG).read().split('\n')
T = [t for t in T if not re.match(r'\| B1[a-z]+ \|', t)]            # re-run safe
j = next(i for i, t in enumerate(T) if t.startswith('| B3 |')) + 1
T[j:j] = new
open(LOG, 'w').write('\n'.join(T))
print('md', MD, 'checklist rows', len(new))
for t in new[:25]: print(t[:260])
