#!/usr/bin/env python3
"""HK Unlocked no-repeat guard (owner, 2026-11-22: "make it better and better and don't repeat").

  python3 norepeat.py check <reel_folder>     # exit 1 + reason if the topic repeats an earlier Reel
  python3 norepeat.py add <reel_folder>       # record it in hkunlocked/used_topics.json (qa.py does this on GATE PASS)
  python3 norepeat.py list [word]             # what has been used (optionally filtered)

job.json needs:  "topic": {"place": "Star Ferry", "angle": "harbour crossing for HK$4", "category": "transport", "tags": ["star ferry", "ferry"]}
                 "improve": {"fixes": "<one weakness of the previous Reel, fixed here>", "new": "<one technique from a top HK page, first use here>", "from": "<page or reel it was seen on>"}
category is one of: eats, free, transport, opening, event, hike, attraction, shopping, crossborder, brief, poll, tips.
Rules: (1) the same place or a shared SPECIFIC tag within 30 days = repeat. (2) the same place with a similar angle at ANY time = repeat.
(3) the same angle wording (>= 60 % shared words) anywhere = repeat. Generic places ("Hong Kong", "Macau", "Shenzhen" ...) only count in rules 2-3.
(4) the same category as yesterday's Reel, or a 3rd time in 7 days = repeat (poll and brief do not count). (5) a hook that opens with the same 3 words
as an earlier hook = repeat. (6) "improve.new" must not repeat an earlier entry of hkunlocked/improve_log.md (better every time, never the same trick twice as "new").
Owner-requested remake: add "repeat_ok": "<the owner's words>" to topic; the check then passes and prints the note.
"""
import datetime as dt, json, os, re, sys

_H = os.path.dirname(os.path.abspath(__file__))
# the workspace copy is the master; the kit repo carries a mirror at hkunlocked/used_topics.json for runs on a fresh machine
REG = next((p for p in (os.environ.get('HK_USED', ''), '/home/user/workspace/hkunlocked/used_topics.json', os.path.join(_H, '..', '..', 'hkunlocked', 'used_topics.json'),
                        os.path.join(_H, '..', '..', 'used_topics.json')) if p and os.path.exists(p)), '/home/user/workspace/hkunlocked/used_topics.json')
GENERIC = {'hong kong', 'hk', 'macau', 'shenzhen', 'guangzhou', 'zhuhai', 'foshan', 'guangdong', 'kowloon', 'new territories', 'hong kong island',
           'central', 'tsim sha tsui', 'mong kok', 'causeway bay', 'ferry', 'tram', 'mtr', 'bus', 'minibus', 'night out', 'this week', 'bbq'}
CATS = {'eats', 'free', 'beach', 'transport', 'opening', 'event', 'hike', 'attraction', 'shopping', 'crossborder', 'brief', 'poll', 'tips', 'nightlife'}   # nightlife: lead 7 Dec
LOG = os.path.join(os.path.dirname(REG), 'improve_log.md')
STOP = set('a an the of for to in on at and or with by from is are this that your you we our hk new free best top how what why 2026 2027'.split())


def norm(s): return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9$.& ']", ' ', s.lower())).strip()
def toks(s): return {w for w in norm(s).split() if w not in STOP and len(w) > 1}
def load(all_=False):
    """entries marked status 'parked' (built, NOT posted) are skipped so they never block a later Reel"""
    d = json.load(open(REG)) if os.path.exists(REG) else []
    return d if all_ else [e for e in d if 'parked' not in str(e.get('status', ''))]


def clash(t, e, today):
    place, eplace = norm(t['place']), norm(e['place'])
    tags, etags = {norm(x) for x in t.get('tags', [])} | {place}, {norm(x) for x in e.get('tags', [])} | {eplace}
    age = (today - dt.date.fromisoformat(e['date'])).days
    same_place = place == eplace or (place not in GENERIC and (place in etags or eplace in tags))
    shared = (tags & etags) - GENERIC
    a, b = toks(t['angle']), toks(e['angle']); sim = len(a & b) / max(1, min(len(a), len(b)))
    if (same_place and place not in GENERIC or shared) and age <= 30:
        return f"same place/tag {sorted(shared) or [place]} used {age} days ago ({e['date']} {e['slug']}); wait 30 days or pick another place"
    if same_place and sim >= 0.4:
        return f"same place with a similar angle as {e['date']} {e['slug']} (\"{e['angle']}\"); needs a clearly new angle"
    if sim >= 0.6 and len(a) >= 3:
        return f"same angle wording as {e['date']} {e['slug']} (\"{e['angle']}\")"
    return None


def main(argv):
    if len(argv) >= 1 and argv[0] == 'list':
        for e in load():
            line = f"{e['date']}  {e['place']} | {e['angle']} | {', '.join(e.get('tags', []))}  [{e['slug']}]"
            if len(argv) < 2 or argv[1].lower() in line.lower(): print(line)
        return 0
    if len(argv) < 2 or argv[0] not in ('check', 'add'): print(__doc__); return 2
    D = os.path.abspath(argv[1]); job = json.load(open(f'{D}/job.json')); t = job.get('topic')
    if not t or not t.get('place') or not t.get('angle'):
        print('NOREPEAT FAIL: job.json has no "topic": {"place": ..., "angle": ..., "tags": [...]} (see norepeat.py header)'); return 1
    slug = job.get('slug') or os.path.basename(D); reg = [e for e in load() if e['slug'] != slug]
    today = dt.date.fromisoformat(job.get('date') or dt.date.today().isoformat())
    if argv[0] == 'check':
        hits = [m for m in (clash(t, e, today) for e in reg) if m]
        c = t.get('category')
        if c not in CATS: hits.append(f'topic.category must be one of {sorted(CATS)}')
        elif c not in ('poll', 'brief'):
            ages = [(today - dt.date.fromisoformat(e['date'])).days for e in reg if e.get('category') == c]
            if any(a == 1 for a in ages): hits.append(f'category "{c}" was yesterday; pick a different kind of topic today')
            elif sum(1 <= a <= 6 for a in ages) >= 2: hits.append(f'category "{c}" already used twice in the last 7 days')
        hook = ' '.join(norm(job['lines'][0]['text']).split()[:3]) if job.get('lines') else ''
        for e in reg:
            if hook and hook == ' '.join(norm(e.get('hook', '')).split()[:3]): hits.append(f"hook opens like {e['date']} {e['slug']} (\"{e['hook'][:50]}\"); write a new opening")
        im = job.get('improve') or {}
        if len(im.get('fixes', '')) < 15 or len(im.get('new', '')) < 15 or not im.get('from'): hits.append('job.json "improve" needs fixes, new and from (see header)')
        elif os.path.exists(LOG):
            old = [toks(l.split('NEW:', 1)[1]) for l in open(LOG) if 'NEW:' in l and f'[{slug}]' not in l]; n = toks(im['new'])
            if any(len(n & o) / max(1, min(len(n), len(o))) >= 0.7 for o in old): hits.append('improve.new repeats an earlier improvement in improve_log.md; bring a different technique')
        if hits and not t.get('repeat_ok'):
            print('NOREPEAT FAIL: ' + ' ; '.join(hits[:3])); return 1
        print('NOREPEAT OK' + (f" (owner remake: {t['repeat_ok']})" if hits else f' ({len(reg)} earlier Reels checked)')); return 0
    reg.append(dict(date=today.isoformat(), slug=slug, place=t['place'], angle=t['angle'], category=t.get('category'), tags=t.get('tags', []), hook=job['lines'][0]['text'] if job.get('lines') else '', look=job.get('look', 'map_day'), theme=job.get('theme', 'SKETCHBOOK'), format_row=job.get('format_row'), opener_pattern=job.get('opener_pattern'), route_guide=bool(job.get('route_guide'))))
    im = job.get('improve') or {}
    if im:
        keep = [l for l in open(LOG)] if os.path.exists(LOG) else ['# HK Unlocked improvement log (one line per Reel; norepeat.py writes it)\n']
        keep = [l for l in keep if f'[{slug}]' not in l] + [f"- {today.isoformat()} [{slug}] FIXED: {im.get('fixes')} | NEW: {im.get('new')} | FROM: {im.get('from')}\n"]
        open(LOG, 'w').writelines(keep)
    json.dump(reg, open(REG, 'w'), ensure_ascii=False, indent=1); print('recorded', slug); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
