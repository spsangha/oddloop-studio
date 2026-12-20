# Builds the shot list, HUD states and sound events from the episode script and voice timing.
import json, importlib.util, os

FPS = 30


def load_episode(path):
    spec = importlib.util.spec_from_file_location('episode', path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def fake_timing(ep, wps=2.6, gap=0.3):
    """stand-in timing for local still tests: words / 2.6 per second."""
    t = 0.12; out = []
    for i, l in enumerate(ep.L):
        words = (l.get('say') or l['en']).split()
        d = max(len(words) / wps, 0.9); ws = []
        for k, w in enumerate(words):
            ws.append({'w': w, 's': round(t + d * k / len(words), 3), 'e': round(t + d * (k + 1) / len(words), 3)})
        out.append({'i': i, 'start': round(t, 3), 'end': round(t + d, 3), 'words': ws})
        t += d + gap + l.get('pause', 0)
    return {'lines': out, 'total': round(t + 0.6, 3)}


def shot_key(v):
    k = v['k']
    if k == 'kit': return ('kit', v.get('set'), v.get('night', False), v.get('dish'))
    if k == 'split': return ('split',)
    if k in ('sec', 'fut', 'bill'): return (k,)
    if k == 'map': return ('map', v.get('m'), v.get('route'))
    if k == 'quiz': return ('quiz', v['q'][0])
    if k == 'end': return ('end', v.get('phase') == 0)
    if k == 'tl': return ('tl', v['year'], v.get('art'))
    if k == 'num': return ('num', v['num'], v.get('unit'))
    if k == 'steps': return ('steps', tuple(x[0] for x in v['items']))
    return (k, json.dumps(v, sort_keys=True, ensure_ascii=False, default=str))


def build(ep, timing):
    T = timing['lines']; total = timing['total']
    lines = []
    for i, l in enumerate(ep.L):
        s = 0.0 if i == 0 else T[i]['start'] - 0.15
        e = total if i == len(ep.L) - 1 else T[i + 1]['start'] - 0.15
        lines.append(dict(l, i=i, t0=s, t1=e, vs=T[i]['start'], ve=T[i]['end'], words=T[i]['words']))
    # shots
    shots = []
    for l in lines:
        key = shot_key(l['v'])
        if shots and shots[-1]['key'] == key: shots[-1]['t1'] = l['t1']; shots[-1]['lines'].append(l['i'])
        else: shots.append({'key': key, 't0': l['t0'], 't1': l['t1'], 'lines': [l['i']]})
    # HUD state per line (persist)
    clock, spend, cch = None, None, None
    for l in lines:
        h = l.get('hud') or {}
        prev = spend
        if 'clock' in h: clock = h['clock']; cch = l['ch']
        l['clock_ch'] = cch
        if 'spend' in h: spend = h['spend']
        l['clock'], l['spend'], l['spend_prev'] = clock, spend, prev if prev is not None else spend
    # chapter starts
    chap_t = {}
    for l in lines:
        chap_t.setdefault(l['ch'], l['t0'])
    # sound events
    ev = []
    for l in lines:
        v = l['v']
        if v['k'] == 'chap': ev.append({'t': l['t0'] + 0.15, 'type': 'chime'})
        if l.get('quiz'):
            for k in range(3): ev.append({'t': l['ve'] + 0.25 + k * 1.0, 'type': 'tick'})
        if v['k'] == 'quiz' and v.get('reveal'): ev.append({'t': l['vs'] + 0.05, 'type': 'ding'})
        h = l.get('hud') or {}
        if 'spend' in h and h['spend'] and l['spend_prev'] != h['spend']: ev.append({'t': l['vs'] + 0.4, 'type': 'coin'})
        if l.get('mum'): ev.append({'t': l['vs'] + 0.3, 'type': 'buzz'})
        if l.get('pop'): ev.append({'t': l['vs'] + 0.35, 'type': 'pop'})
    import sets as S
    amb = []
    for sh in shots:
        k = sh['key']
        typ = S.AMBI.get(k[1], 'street') if k[0] == 'kit' else 'vinyl' if k[0] in ('tl', 'split') else 'train' if k[0] == 'map' and k[1] == 'hsr' else 'room'
        if k[0] == 'end' and not k[1]: typ = 'harbour'
        amb.append({'t0': sh['t0'], 't1': sh['t1'], 'type': typ})
    return dict(lines=lines, shots=shots, total=total, events=sorted(ev, key=lambda e: e['t']), ambience=amb, chap_t=chap_t)
