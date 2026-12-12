# Sandbox side of the one-pod HumGen cast run: python3 runpod/hg_cast_sync.py [--once]
# Polls the pod's status, downloads every finished out/<slug>.tgz, runs the Lab skin gate (character vs its HumGen default,
# hair-hidden cheek patches: dE <= 6, |dL| <= 5), keeps small thumbs, streams blend + renders + settings + .md to the PRIVATE
# kw-assets repo as git blobs (no local clone pull; sandbox disk is tiny) and commits every 12 characters.
import json, os, sys, time, glob, base64, subprocess, tarfile, shutil, urllib.request
import numpy as np
from PIL import Image
D = '/tmp/cf/hg_cast'; IN = D + '/in'; TH = D + '/th'; ST = D + '/sync_state.json'
OSR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = {c['slug']: c for c in json.load(open(OSR + '/runpod/hg_cast_plan.json'))}
env = dict(l.strip().split('=', 1) for l in open(D + '/session.env') if '=' in l); T = open('/tmp/rp_tok').read().strip(); U = env['U']
REPO = 'spsangha/kw-assets'; BR = 'studio'; DAY = 'studio/hg_cast_2026-12-12'
S = json.load(open(ST)) if os.path.exists(ST) else dict(done={}, pending=[], commits=[], failed={})
def save(): json.dump(S, open(ST, 'w'), indent=1)
def get(path, out=None, tries=3):
    err = ''
    for k in range(tries):   # curl: the RunPod proxy refuses Python's default client (403)
        r = subprocess.run(['curl', '-sf', '-m', '600', '-o', out or '-', f'{U}/{path}'], capture_output=True)
        if r.returncode == 0: return r.stdout.decode() if out is None else True
        err = r.returncode; time.sleep(5)
    print('GET FAIL', path, err, flush=True); return None
def gh(args, inp=None):
    r = subprocess.run(['gh', 'api'] + args + (['--input', inp] if inp else []), capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[:300])
    return json.loads(r.stdout) if r.stdout.strip() else {}
def blob(path):
    j = D + '/blob.json'
    with open(path, 'rb') as f, open(j, 'w') as o:
        o.write('{"encoding": "base64", "content": "'); o.write(base64.b64encode(f.read()).decode()); o.write('"}')
    try: return gh(['-X', 'POST', f'repos/{REPO}/git/blobs'], j)['sha']
    finally: os.remove(j)
def commit(msg):
    if not S['pending']: return
    head = gh([f'repos/{REPO}/git/ref/heads/{BR}'])['object']['sha']; base = gh([f'repos/{REPO}/git/commits/{head}'])['tree']['sha']
    tj = D + '/tree.json'; json.dump({'base_tree': base, 'tree': [dict(path=p, mode='100644', type='blob', sha=s) for p, s in S['pending']]}, open(tj, 'w'))
    tree = gh(['-X', 'POST', f'repos/{REPO}/git/trees'], tj)['sha']; os.remove(tj)
    cj = D + '/commit.json'; json.dump({'message': msg + '\n\nCo-authored-by: Perplexity <noreply@perplexity.ai>', 'tree': tree, 'parents': [head]}, open(cj, 'w'))
    c = gh(['-X', 'POST', f'repos/{REPO}/git/commits'], cj)['sha']; os.remove(cj)
    rj = D + '/ref.json'; json.dump({'sha': c}, open(rj, 'w')); gh(['-X', 'PATCH', f'repos/{REPO}/git/refs/heads/{BR}'], rj); os.remove(rj)
    S['commits'].append(c[:7]); S['pending'] = []; save(); print('COMMIT', c[:7], msg)
def lab(rgb):
    c = rgb / 255.0; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883]); f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def patch(img, pts):
    im = np.asarray(Image.open(img).convert('RGB')).astype(np.float64); H, W = im.shape[:2]; r = max(3, int(0.025 * W)); v = []
    for x, y in pts.values():
        cx, cy = int(x * W), int(y * H); v.append(lab(im[cy - r:cy + r, cx - r:cx + r].reshape(-1, 3)).mean(0))
    return np.mean(v, 0)
def gate(d, rj):
    lp = rj.get('lab_points', {})
    if 'ref' not in lp: return None
    a, b = patch(f'{d}/lab_char.jpg', lp['char']), patch(f'{d}/lab_ref.jpg', lp['ref'])
    de, dl = float(np.linalg.norm(a - b)), float(a[0] - b[0])
    return dict(dE=round(de, 2), dL=round(dl, 2), char=[round(x, 1) for x in a], ref=[round(x, 1) for x in b], ok=de <= 6 and abs(dl) <= 5)
def dest(slug, P):
    g = P.get('group', 'start')
    if g == 'named': return f"humgen/cast_hg/named/{P['name']}", f"{DAY}/named/{P['name']}/"
    if g == 'outfit': return f"humgen/cast_hg/outfits/{P['gender']}_{P['outfit_tag'].replace(' ', '_')}", f"{DAY}/outfits/{slug}_"
    return f"humgen/cast_hg/{slug}", f"{DAY}/start/{slug}_"
def md(slug, P, s, rj, g):
    L = [f"# {P.get('name')} ({slug})", '', f"HumGen 4 build, {time.strftime('%d %b %Y')}, rules: oddloop runpod/HUMGEN_MANUAL_RULES.md", '',
         f"- starting human: `{P['preset']}` ({P['gender']}, {P.get('ethnicity')})", f"- hair: `{P['hair']}`", f"- facial hair: `{P.get('face_hair')}`",
         f"- outfit: `{P['outfit']}`", f"- footwear: `{P['footwear']}`", f"- HumGen colour fields: {s.get('recolor') or 'HG default colours'}",
         f"- skin: HumGen default values, 4K texture, SSS on; accurate hair shader; hair quality high" + (" (Ben: 10 Dec approved BEST sliders)" if P.get('ben') else ''),
         f"- pose: `{s.get('pose')}`", f"- HG clipping standing {s.get('hgclip_standing')} / seated {s.get('hgclip_seated')} (HG test limit 0.05)",
         f"- rule checks: {'PASS' if s.get('checks_pass') else 'FAIL'} {s.get('checks')}",
         f"- Lab skin gate vs HG default: {g if g else 'n/a (outfit build, same character as its named file)'}",
         f"- views rendered (s): {rj.get('times')}", '']
    return '\n'.join(L)
def handle_ref(slug):   # untouched HumGen preset (from_preset) render, for the side-by-side check vs HG's own previews
    tg = f'{IN}/{slug}.tgz'
    if not get(f'out?t={T}&n={slug}.tgz', tg): return False
    with tarfile.open(tg) as tf: tf.extractall(IN, members=[m for m in tf.getmembers() if m.name.endswith('.jpg') and 'lab_' not in m.name])
    os.remove(tg); d = f'{IN}/{slug}'; os.makedirs(f'{TH}/{slug}', exist_ok=True)
    for j in sorted(glob.glob(f'{d}/{slug}_*.jpg')):
        v = os.path.basename(j)[len(slug) + 1:-4]; S['pending'].append([f'{DAY}/hg_default/{slug[4:]}_{v}.jpg', blob(j)])
        im = Image.open(j).convert('RGB'); im.thumbnail((480, 480)); im.save(f'{TH}/{slug}/{v}.jpg', quality=85)
    shutil.rmtree(d); S['done'][slug] = dict(ref=True); save(); print('SYNCED', slug, flush=True); return True
def handle(slug):
    if slug.startswith('ref_'): return handle_ref(slug)
    P = PLAN[slug]; tg = f'{IN}/{slug}.tgz'
    if not get(f'out?t={T}&n={slug}.tgz', tg): return False
    with tarfile.open(tg) as tf: tf.extractall(IN)
    os.remove(tg); d = f'{IN}/{slug}'
    s = json.load(open(f'{d}/{slug}_settings.json')); rj = json.load(open(f'{d}/{slug}_render.json')); g = gate(d, rj)
    base, rp = dest(slug, P); os.makedirs(f'{TH}/{slug}', exist_ok=True)
    open(f'{d}/{slug}.md', 'w').write(md(slug, P, s, rj, g))
    S['pending'].append([base + '.blend', blob(f'{d}/{slug}.blend')])
    S['pending'].append([base + '.md', blob(f'{d}/{slug}.md')]); S['pending'].append([base + '_settings.json', blob(f'{d}/{slug}_settings.json')])
    for j in sorted(glob.glob(f'{d}/{slug}_*.jpg')):
        v = os.path.basename(j)[len(slug) + 1:-4]; S['pending'].append([rp + v + '.jpg', blob(j)])
        im = Image.open(j).convert('RGB'); im.thumbnail((480, 480)); im.save(f'{TH}/{slug}/{v}.jpg', quality=85)
    for k in ('lab_char', 'lab_ref'):
        if os.path.exists(f'{d}/{k}.jpg'): im = Image.open(f'{d}/{k}.jpg').convert('RGB'); im.thumbnail((240, 240)); im.save(f'{TH}/{slug}/{k}.jpg', quality=85)
    shutil.rmtree(d)
    S['done'][slug] = dict(lab=g, checks_pass=s.get('checks_pass'), checks=s.get('checks'), clip_st=s.get('hgclip_standing'), clip_sit=s.get('hgclip_seated'),
                           seated_ok=s.get('seated_clip_under_5pct'), views=list(rj.get('times', {})), t=rj.get('total'))
    save(); print('SYNCED', slug, 'lab', g and (g['dE'], g['dL'], g['ok']), 'checks', s.get('checks_pass'), flush=True); return True
once = '--once' in sys.argv; n_since = 0
while True:
    stt = get(f'status?t={T}') or ''
    for l in stt.splitlines():
        p = l.split()
        if len(p) > 2 and p[1] in ('CHAR_FAILED', 'BUILD_FAILED'): S['failed'][p[2]] = l
    done = [l.split()[2] for l in stt.splitlines() if ' CHAR_DONE ' in l]
    todo = [x for x in done if x not in S['done']]
    for x in todo:
        try:
            if handle(x): n_since += 1; S['failed'].pop(x, None)
        except Exception as e: print('SYNC ERROR', x, e, flush=True)
        if n_since >= 12: commit(f'HumGen cast (HG manual): {len(S["done"])} characters so far'); n_since = 0
    alld = 'ALL DONE' in stt or 'RERUN DONE' in stt
    if alld and not [x for x in done if x not in S['done']]:
        commit(f'HumGen cast (HG manual): {len(S["done"])} characters'); print('SYNC COMPLETE', len(S['done']), 'failed', list(S['failed'])); break
    if once: commit('HumGen cast partial'); break
    time.sleep(20)
