# Plan the HumGen cast: one entry per starting human in Base_Humans_V4_1 (+ Ben), HumGen library items only.
#   python3 hg_cast_plan.py <content/models dir> <hair list> <clothes list>  -> runpod/hg_cast_plan.json
# Rules (runpod/HUMGEN_MANUAL_RULES.md): keep each preset's OWN HumGen hairstyle / facial hair unless that style is already
# used by an earlier character (then the closest unused HG style in the same category / age band). Presets that ship
# without hair get an unused age/gender/ethnicity-fitting HG style. Outfit + footwear from the HG library, rotated so
# repeats are minimal (Pirate excluded: costume). Order: Ben first, then named presets, then the base presets.
import json, glob, os, sys, collections
M, HL, CL = sys.argv[1:4]
hair = [l.strip() for l in open(HL) if l.strip()]
clothes = [l.strip() for l in open(CL) if l.strip() and 'Pirate' not in l]
FACE = ['hair/face_hair/Beard/Goatee.json', 'hair/face_hair/Beard/Full_Beard_1.json', 'hair/face_hair/Beard/Groomed_Beard_1.json',
        'hair/face_hair/Other/Stubble_Short.json', 'hair/face_hair/Other/Stubble_Long.json', 'hair/face_hair/Mustache/Stubble_Mustache_1.json',
        'hair/face_hair/Mustache/Large_Mustache_[Short].json', 'hair/face_hair/Mustache/Large_Mustache_[Full].json',
        'hair/face_hair/Mustache/Handlebar_Mustache.json']
norm = lambda p: p.replace('\\', '/') if p else None
chars = []
for f in sorted(glob.glob(os.path.join(M, '*', '*', '*.json'))):
    g, cat, nm = f.split(os.sep)[-3], f.split(os.sep)[-2], os.path.basename(f)[:-5]
    d = json.load(open(f)); h = d['hair']
    own = norm((h.get('regular_hair') or {}).get('set')); fh = norm((h.get('face_hair') or {}).get('set'))
    if own and not own.endswith('.json'): own = next((x for x in hair if x.startswith(f'hair/head/{g}/') and x.endswith('/' + own + '.json')), own)
    if fh and not fh.endswith('.json'): fh = None
    eth = cat.replace(' presets', '').replace(' Presets', '')
    if nm.startswith('Asian') and cat.startswith('Black'): eth = 'Black'      # 'female/Black presets/Asian 5.json' ships in the Black folder
    chars.append(dict(preset=f'models/{g}/{cat}/{nm}.json', gender=g, ethnicity=eth, name=nm, base='resets' in cat,
                      age=d['age']['set'], own_hair=own, own_face_hair=fh,
                      slug=f'{g}_{cat}_{nm}'.replace(' ', '_')))
chars.sort(key=lambda c: (c['base'], c['gender'], c['ethnicity'], c['name']))
use_h, use_f, use_o, use_s = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
def hcat(p): return p.split('/')[3]
def fit(c, p):
    k, old, eth = hcat(p), c['age'] >= 50, c['ethnicity']
    if 'Stylized' in p: return 20
    if old: s = {'Aged': 0, 'Short': 1, 'Long': 2 if c['gender'] == 'female' else 4, 'Regular': 3, 'Curls': 6}[k]
    else: s = {'Aged': 12, 'Short': 0, 'Long': 0, 'Regular': 0, 'Curls': 0}[k]
    if k == 'Curls' or 'Curl' in p or 'Dread' in p or 'Afro' in p: s += {'Black': 0, 'Hispanic': 3}.get(eth, 6)
    elif eth == 'Black' and k == 'Short': s -= 1
    if c['gender'] == 'female' and any(x in p for x in ('Mohawk', 'Flat top', 'Bald Top', 'Spiked Up', 'Buzzcut', 'Undercut')): s += 7
    if c['gender'] == 'male' and any(x in p for x in ('Mohawk', 'Spiked Up')): s += 3
    return s
FAM = lambda p: p.split('/')[2]
taken = {}
for c in chars:                      # pass 1: the first character with a given own HG style keeps it
    if c.get('ben'): c['hair'] = 'hair/head/male/Regular/Pixie Messy.json'; taken[(c['gender'], 'Pixie Messy.json')] = 1; continue
    k = (c['gender'], os.path.basename(c['own_hair'] or 'x'))
    if c['own_hair'] and k not in taken: c['hair'] = c['own_hair']; taken[k] = 1
for c in chars: 
    if c.get('hair'): use_h[(c['gender'], os.path.basename(c['hair']))] += 1
for c in chars:                      # pass 2: everyone else gets the best-fitting least-used HG style
    if c.get('hair'): continue
    g = c['gender']; opts = [p for p in hair if p.startswith(f'hair/head/{g}/')]; own = c['own_hair']
    cost = lambda p: 4 * use_h[(g, os.path.basename(p))] + fit(c, p) + (0 if not own or hcat(p) == hcat(own) else 1)
    c['hair'] = min(opts, key=lambda p: (cost(p), p)); use_h[(g, os.path.basename(c['hair']))] += 1
for c in chars: c['hair_kept_from_preset'] = c['hair'] == c['own_hair']
nb = 0
for c in sorted(chars, key=lambda c: (c['own_face_hair'] is None,)):   # own facial hair first
    c['face_hair'] = None
    if c['gender'] != 'male' or c.get('ben'): continue
    own = c['own_face_hair']
    if not own:
        if not c['base']: continue
        nb += 1
        if nb % 3: continue                                            # every third base male gets HG facial hair
    fo = sorted(FACE, key=lambda p: (0 if p == own else (1 if own and FAM(p) == FAM(own) else 4)) + (3 if 'Handlebar' in p else 0) + 1.5 * use_f[p])
    c['face_hair'] = fo[0]; use_f[c['face_hair']] += 1
for c in chars:
    g = c['gender']
    outs = [p for p in clothes if p.startswith(f'outfits/{g}/')]
    if c.get('ben'): c['outfit'] = 'outfits/male/Casual/Casual_Weekday.blend'
    else:
        old = c['age'] >= 50
        pen = lambda p: (2 if old and any(x in p for x in ('Beach', 'Skinny', 'Flight', 'Bomber', 'New_Intern', 'Springtime', 'Tip Top')) else 0) + \
                        (2 if not old and any(x in p for x in ('Golf', 'CEO')) else 0)
        c['outfit'] = min(outs, key=lambda p: (use_o[p] * 10 + pen(p), use_o[p], p))
    use_o[c['outfit']] += 1
    shoes = [p for p in clothes if p.startswith(f'footwear/{g}/')]
    o = c['outfit']; office = any(x in o for x in ('Office/', 'Suit', 'Lawyer', 'Stock', 'CEO', 'Presentation', 'Dresscode', 'Intern', 'Kimono', 'Dress.blend'))
    pref = [s for s in shoes if ('Dress_Shoe' in s) == office] or shoes
    if 'Winter' in o or 'Frosty' in o: pref = [s for s in shoes if 'Boot' in s] or pref
    if c.get('ben'): c['footwear'] = f'footwear/male/Sneakers/HG_Leather_Sneakers_Male.blend'
    else: c['footwear'] = min(pref, key=lambda s: (use_s[s], s))
    use_s[c['footwear']] += 1
F18 = ['front', 'three_quarter', 'left', 'right', 'back', 'back_34', 'face', 'face_34', 'face_profile', 'face_2x', 'hair_back',
       'hands', 'shoes', 'clothes', 'indoor', 'smile', 'surprised', 'walking']
FO = ['front', 'three_quarter']
pre = {c['name']: c for c in chars if not c['base']}
def N(name, slot, preset, hair, outfit, footwear, outfit_tag, recolor=None, face_hair=None, main=True, **kw):
    b = dict(pre[preset]); g = b['gender']
    e = dict(b, slug=f'named_{name}' + ('' if main else f'_{outfit_tag}'), name=name, cast_slot=slot, group='named' if main else 'named_outfit',
             outfit_tag=outfit_tag, hair=f'hair/head/{g}/{hair}.json', face_hair=face_hair, outfit=f'outfits/{g}/{outfit}.blend',
             footwear=f'footwear/{g}/{footwear}.blend', recolor=recolor or {}, views=F18 if main else FO, base=False,
             hair_kept_from_preset=f'hair/head/{g}/{hair}.json' == b['own_hair'])
    e.update(kw); return e
TEAL, CORAL, NAVY, WHITE = '2A8C8C', 'F26B4E', '1F3257', 'EDEDED'
named = [
 N('Ben', 'm_young_caucasian', 'Nico', 'Regular/Pixie Messy', 'Casual/Casual_Weekday', 'Sneakers/HG_Leather_Sneakers_Male', 'everyday', {'TSHIRT': TEAL}, ben=True, age=26),
 N('Maya', 'f_young_hispanic', 'Tara', 'Long/Bun', 'Casual/Relaxed_Weekday', 'Sneakers/HG_Leather_Sneakers_Female', 'everyday', {'top': CORAL, 'shirt': CORAL, 'jeans': NAVY, 'pants': NAVY, 'trouser': NAVY, 'sneaker': WHITE}),
 N('Howard', 'm_old_caucasian', 'Jack', 'Aged/Short Side Combed', 'Extra Outfits Pack/Lab Tech', 'Office/HG_Leather_Dress_Shoe', 'lab_coat'),
 N('Ruth', 'f_old', 'Johanna', 'Aged/Thin Side Comb', 'Casual/Smart_Casual', 'Office/HG_Suede_Dress_Shoe', 'everyday', {'top': '7B6F82', 'shirt': '7B6F82', 'sweater': '7B6F82'}),
 N('Sam', 'm_second', 'Remy', 'Short/Buzzcut Curly Fade', 'Casual/Stylish_Casual', 'Sneakers/HG_Suede_Sneakers_Male', 'everyday', face_hair='hair/face_hair/Beard/Goatee.json'),
]
# every HumGen outfit (47) on a named character, HG footwear matched (all 16 used): outfits/<gender>_<outfit>.blend
ALL = [l.strip() for l in open(os.path.join(os.path.dirname(CL), 'clothes_all.txt')) if l.strip()]
WHO = {'male': {'Howard': ['Lab Tech', 'Golf Day', 'Suit_N_Tie', 'Relaxed Fit', 'Relaxed_Dresscode', 'Summer_Lawyer', 'Smart_Casual'],
                'Sam': ['Stylish_Casual', 'Open_Suit', 'Stock_Exchange', 'Office_Excursion', 'BBQ_Barry', 'On the road', 'Flight Suit']},
       'female': {'Ruth': ['Smart_Casual', 'CEO', 'Dress', 'Kimono', 'Presentation', 'Open_Suit', 'Relaxed_Dresscode', 'Stock_Exchange', 'Summer_Lawyer', 'Stylish_Casual']}}
DEF = {'male': 'Ben', 'female': 'Maya'}
fw_use = collections.Counter()
for g in ('male', 'female'):
    shoes = [p for p in ALL if p.startswith(f'footwear/{g}/')]
    for o in [p for p in ALL if p.startswith(f'outfits/{g}/')]:
        on = os.path.basename(o)[:-6]; who = next((k for k, v in WHO[g].items() if on in v), DEF[g])
        m = next(x for x in named if x['name'] == who)
        office = any(x in o for x in ('Office/', 'Suit', 'Lawyer', 'Stock', 'CEO', 'Presentation', 'Dresscode', 'Intern', 'Kimono', 'Dress.blend', 'Lab Tech'))
        if 'Pirate' in o: pref = [s for s in shoes if 'Pirate' in s]
        elif 'Frosty' in o or 'Flight' in o or 'On the road' in o: pref = [s for s in shoes if 'Boot' in s and 'Pirate' not in s]
        elif any(x in o for x in ('Beach', 'BBQ', 'Weekend', 'Relaxed Fit', 'Golf')): pref = [s for s in shoes if 'Running' in s or 'Sneaker' in s]
        elif office: pref = [s for s in shoes if 'Dress_Shoe' in s]
        else: pref = [s for s in shoes if 'Sneaker' in s]
        if m['outfit'] == o: fw = m['footwear']
        else: fw = min(pref, key=lambda s: (fw_use[s], s))
        fw_use[fw] += 1
        rc = m['recolor'] if m['outfit'] == o else ({'coat': '777C7F', 'jacket': '777C7F'} if who == 'Ruth' and 'Frosty' in o else {})
        named.append(dict(m, slug=f"outfit_{g}_{on.replace(' ', '_')}", group='outfit', outfit_tag=on, outfit=o, footwear=fw, recolor=rc, views=FO))
    unused = [s for s in shoes if not fw_use[s]]
    for s_ in unused:                      # every HG footwear item must be ready: put it on the outfit whose shoe repeats most
        e = max((x for x in named if x['group'] == 'outfit' and x['gender'] == g and fw_use[x['footwear']] > 1 and 'Pirate' not in x['outfit']), key=lambda x: fw_use[x['footwear']])
        fw_use[e['footwear']] -= 1; e['footwear'] = s_; fw_use[s_] += 1
chars = named + chars
json.dump(chars, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hg_cast_plan.json'), 'w'), indent=1)
print(len(chars), 'characters;', 'hair repeats', sum(v - 1 for v in use_h.values() if v > 1), 'outfit max', max(use_o.values()),
      'face hair', dict(use_f))
for c in chars[:len(named)]: print(c['slug'], os.path.basename(c['hair']), c.get('face_hair'), c['outfit'], c['footwear'], c['recolor'])
for c in chars[len(named):]: print(f"{c['slug']:38s} {c['age']:3d} {os.path.basename(c['hair'])[:-5]:22s} {'keep' if c['hair_kept_from_preset'] else 'new ':4s} "
                      f"{(os.path.basename(c['face_hair'])[:-5] if c['face_hair'] else '-'):20s} {os.path.basename(c['outfit'])[:-6]:20s} {os.path.basename(c['footwear'])[:-6]}")
