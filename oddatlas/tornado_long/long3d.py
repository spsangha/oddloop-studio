# Odd Atlas - Tornado Alley long video (and the Dixie Alley Short) - code-built 3D, Blender 4.2, Eevee Next.
# Scenes: relief globe + DEM patches (North America, Europe, South Asia), real SPC tornado data,
# prairie diorama, damage-scale street, 1887/1948 desk, forest (night storm and satellite view).
# Every shot is timed from the voice-over (chunks.json + words.json): speech first, picture fitted to it.
# usage: blender -b -P long3d.py -- cues OUT.json | frames A B [STEP] | stills F1,F2 | blend OUT.blend
# env: PROJ=long|shortb   VO=dir with chunks.json/words.json   TOR_ASSETS=assets dir   SAMPLES=8   PCT=100
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lib3d as L
from lib3d import fr, ss, ramp, pop, unit, sph, frame_at, look, key_fn, vis, mat, img_mat, vkey, lin_extrap, new_obj
from lib3d import grid_mesh, set_key, piece, gn_group, G, vortex, fall, catmull, stream, tube, storm, funnel, spin, east_north_up
A = os.environ.get('TOR_ASSETS', os.path.join(HERE, 'assets'))
PROJ = os.environ.get('PROJ', 'long')
VO = os.environ.get('VO', os.path.join(HERE, 'vo_' + PROJ))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['cues', 'cues.json']
MODE = argv[0]
FPS = 30; R = L.R
CH = json.load(open(os.path.join(VO, 'chunks.json'))); WD = json.load(open(os.path.join(VO, 'words.json')))
DUR = round(CH[-1]['t1'] + 1.2, 2); NF = int(round(DUR * FPS))
PORTRAIT = os.environ.get('ORIENT') == 'portrait'
W_, H_ = (1080, 1920) if PORTRAIT else (1920, 1080)
bpy.ops.wm.read_factory_settings(use_empty=True)
L.setup(FPS, NF, DUR, A); sc = L.sc
D0 = Vector((500, 0, 0)); MP = Vector((1000, 0, 0)); EP = Vector((1500, 0, 0)); FP = Vector((2000, 0, 0))

# ---------------------------------------------------------------- voice-over lookups
def C(p):
    for c in CH:
        if c['text'].startswith(p): return c
    raise KeyError(p)
def has(p): return any(c['text'].startswith(p) for c in CH)
def t0(p): return C(p)['t0']
def t1(p): return C(p)['t1']
def cut(p): return round(t0(p) - 0.12, 3)
def norm(s): return ''.join(ch for ch in s.lower() if ch.isalnum())
def w(p, word, n=0):
    c = C(p); k = 0
    for x in WD:
        if c['t0'] - 0.01 <= x['t0'] <= c['t1'] + 0.01 and norm(x['w']).startswith(norm(word)):
            if k == n: return x['t0']
            k += 1
    raise KeyError((p, word))
def sec0(name): return min(c['t0'] for c in CH if c['sec'] == name)

# ---------------------------------------------------------------- shots: ('orb', [(t, lon, lat, alt, dist, heading, tilt)...]) or ('free', [(t, pos, tgt)...])
SHOTS = []
def orb(*keys): SHOTS.append(('orb', list(keys)))
def free(*keys): SHOTS.append(('free', list(keys)))
def V(base, x, y, z): return base + Vector((x, y, z))

if PROJ == 'long':
    # hook
    orb((0.0, -97, 38.0, 0, 19, 0, 12), (t1('Every year'), -97, 37.5, 0, 23, 0, 10))
    orb((cut("That's about 3"), -97, 37.5, 0, 23, 0, 10), (t1("That's about 3"), -75, 28, 0, 36, 0, 4))
    orb((cut("That's more than three"), -75, 28, 0, 36, 0, 4), (t1("That's more than three"), -95, 36, 0, 27, 0, 8))
    orb((cut('So why does it'), -95, 36, 0, 27, 0, 8), (t1('So why does it'), -98, 38, 0, 17, 0, 32))
    orb((cut('In 1925, a single'), -89.6, 37.7, 0, 4.4, 0, 34), (t1('It crossed three'), -88.9, 37.9, 0, 4.9, 8, 40))
    free((cut('In the next few'), V(D0, 7.5, -12.5, 5.0), V(D0, 0, 0, 2.6)), (w('In the next few', 'how') - 0.1, V(D0, 6.0, -11.0, 4.4), V(D0, 0, 0, 2.6)))
    free((w('In the next few', 'how') - 0.1, V(EP, -6, -9, 3.2), V(EP, -2, 0, 0.6)), (w('In the next few', 'and', 0) - 0.1, V(EP, -1, -9, 3.0), V(EP, 2, 0, 0.6)))
    orb((w('In the next few', 'and', 0) - 0.1, 88, 22, 0, 16, 0, 20), (t1('In the next few'), 90, 23.8, 0, 10, 0, 28))
    orb((cut("It wasn't in America"), 90, 23.8, 0, 10, 0, 28), (t1("It wasn't in America"), 88, 23, 0, 13, 0, 22))
    orb((cut("And here's the strangest"), -1.8, 52.8, 0, 10, 0, 16), (t1("And here's the strangest"), -1.6, 52.6, 0, 7.5, 0, 16))
    # setup
    free((cut('A tornado is a spinning'), V(D0, 8.5, -14, 4.6), V(D0, 0, 0, 2.6)), (t1('The average one'), V(D0, 6.5, -11.5, 4.2), V(D0, 0, 0, 2.6)))
    free((cut('But the fastest winds'), V(D0, 4.2, -7.5, 2.0), V(D0, 0.3, 0, 1.6)), (t1("That's about five times"), V(D0, 3.4, -6.4, 1.8), V(D0, 0.3, 0, 1.7)))
    free((cut('To build a big one'), V(D0, 0, -16, 4.0), V(D0, 0, 0, 2.3)), (t1('And winds that change'), V(D0, 1.5, -14.5, 3.8), V(D0, 0, 0, 2.4)))
    orb((cut('Plenty of places'), -40, 30, 0, 34, 0, 4), (t1('Plenty of places'), -85, 34, 0, 33, 0, 6))
    orb((cut('America does, because'), -98, 39, 0, 24, -5, 18), (t1('America does, because'), -99, 35.5, 0, 10.5, 0, 44))
    # recipe
    orb((cut('Start in the south'), -91, 28.5, 0, 9.0, -4, 38), (t1('Start in the south'), -91, 28.5, 0, 7.6, -4, 40))
    orb((cut('Winds carry its damp'), -91, 28.5, 0, 7.6, -4, 40), (t1('Winds carry its damp'), -93, 32.0, 0, 8.8, -6, 46))
    orb((cut('Now look west'), -111, 46, 0, 10.5, 0, 20), (t1('Now look west'), -110, 46, 0, 10.2, 0, 18), (t1('a wall of rock'), -106, 42, 0, 16, 0, 10))
    orb((cut('Air from the Pacific'), -114, 40.0, 0.1, 8.2, 0, 56), (t1('Air from the Pacific'), -108, 40.0, 0.1, 7.8, 0, 54))
    free((cut('That dry air slides'), V(D0, 0, -15, 2.8), V(D0, 0, 0, 2.2)), (t1('Heat builds underneath'), V(D0, 1.0, -13.5, 3.2), V(D0, 0, 0, 2.6)))
    orb((cut('High above, the jet'), -105, 36.5, 0.2, 10.5, 20, 58), (t1('High above, the jet'), -101, 38.5, 0.2, 9.4, 12, 58))
    free((cut('That change in wind'), V(D0, 7.5, -12.5, 5.5), V(D0, 0, 0, 2.0)), (w('That change in wind', 'a', 1), V(D0, 6.5, -11, 4.8), V(D0, 0, 0, 2.0)),
         (t1('That change in wind'), V(D0, 5.5, -10.5, 4.6), V(D0, 0, 0, 2.6)))
    orb((cut('And in the middle'), -100, 39, 0, 13, 0, 40), (t1('And in the middle'), -99, 37, 0, 9.5, 0, 52))
    orb((cut('So they meet head on'), -99, 36, 0, 9.0, 0, 54), (t1('So they meet head on'), -98, 37, 0, 7.0, 6, 60))
    # spring
    orb((cut('In winter, cold'), -95, 36.5, 0, 14.5, 0, 24), (t1('On the Gulf Coast'), -95, 37.5, 0, 13.5, 0, 26))
    orb((cut('And one spring day'), -95, 37.5, 0, 13.5, 0, 26), (t1('And one spring day'), -89.6, 37.8, 0, 5.2, 0, 32))
    # tri-state
    orb((cut('On March 18, 1925'), -90.6, 37.5, 0, 3.4, 0, 40), (t1('On March 18, 1925'), -90.5, 37.5, 0, 3.2, 0, 42))
    orb((cut('For three and a half'), -90.5, 37.5, 0, 3.2, 0, 42), (t1('For three and a half'), -87.9, 38.2, 0, 3.4, 0, 42))
    orb((cut('Its path ran'), -88.4, 38.0, 0, 3.6, 0, 40), (t1('Its path ran'), -89.1, 37.9, 0, 5.4, 0, 32))
    orb((cut("That's roughly the drive"), -89.1, 37.9, 0, 5.4, 0, 32), (w("That's roughly the drive", 'covered') - 0.3, -82, 39.0, 0, 11.5, 0, 18), (t1('That is still the record'), -82, 39.0, 0, 11.0, 0, 18))
    orb((cut('695 people'), -89.1, 37.9, 0, 6.2, 0, 26), (t1('It remains the deadliest'), -89.1, 37.9, 0, 5.6, 0, 26))
    free((cut('And there was no warning'), V(MP, 0, -2.5, 12.5), V(MP, 0, 0.4, 0)), (w('And there was no warning', 'back') - 0.1, V(MP, -2.2, -1.6, 9.0), V(MP, -2.4, 0.2, 0)),
         (t1('He feared'), V(MP, -2.4, -1.4, 7.6), V(MP, -2.5, 0.2, 0)))
    free((cut('First, how do you'), V(EP, -9, -14, 6), V(EP, 0, 0, 0.8)), (t1('First, how do you'), V(EP, -8, -13, 5.5), V(EP, 0, 0, 0.8)))
    # EF scale
    free((cut('Tornadoes destroy the'), V(EP, -11.5, -5.5, 2.2), V(EP, -9.5, 0, 1.6)), (w('Tornadoes destroy the', 'so') - 0.1, V(EP, -10.5, -6.5, 2.0), V(EP, -9.5, 0, 1.0)),
         (t1('Tornadoes destroy the'), V(EP, -8, -9, 2.8), V(EP, -4, 0, 0.6)))
    free((cut('The Enhanced Fujita'), V(EP, -8, -9, 2.8), V(EP, -4, 0, 0.6)), (t1('The Enhanced Fujita'), V(EP, 6, -11, 3.6), V(EP, 2.5, 0, 0.6)))
    free((cut('EF0 starts'), V(EP, -6.2, -4.6, 1.8), V(EP, -6, 0, 0.6)), (t1('about highway speed'), V(EP, -5.8, -4.3, 1.7), V(EP, -6, 0, 0.6)))
    free((cut('EF3 starts'), V(EP, 3.0, -4.6, 1.8), V(EP, 3, 0, 0.5)), (t1('about twice that'), V(EP, 3.2, -4.3, 1.7), V(EP, 3, 0, 0.5)))
    free((cut('And EF5 means'), V(EP, 9.0, -4.6, 2.0), V(EP, 9, 0, 0.3)), (t1('more than three times'), V(EP, 9.2, -4.2, 1.8), V(EP, 9, 0, 0.3)))
    orb((cut('A real example'), -97.5, 35.3, 0, 2.2, 0, 34), (t1('The damage was so'), -97.5, 35.32, 0, 1.6, 0, 40))
    orb((cut('Storms like that are rare'), -97, 38, 0, 17, 0, 14), (t1('About 19 out of 20'), -97, 38, 0, 16, 0, 14))
    orb((cut('So the giants are'), -97, 38, 0, 16, 0, 14), (t1('So the giants are'), -50, 45, 0, 30, 0, 6))
    # England (twist)
    orb((cut("Here's the twist"), -2.0, 52.8, 0, 11.5, 0, 16), (t1("Here's the twist"), -1.6, 52.6, 0, 7.5, 0, 16))
    orb((cut('Picture a square'), -1.6, 52.6, 0, 6.4, 0, 16), (t1('In the United States, about 1.3'), -1.6, 52.5, 0, 6.0, 0, 18))
    free((cut('So why do we never'), V(D0, -1.2, -9.5, 2.6), V(D0, -2.6, 1, 2.2)), (t1('Most English tornadoes'), V(D0, -1.6, -8.6, 2.4), V(D0, -2.6, 1, 2.0)))
    free((cut('Small, weak, and gone'), V(D0, -1.6, -8.6, 2.4), V(D0, -2.6, 1, 2.0)), (w('Small, weak, and gone', 'even') - 0.1, V(D0, -1.8, -8.2, 2.3), V(D0, -2.6, 1, 2.0)))
    orb((w('Small, weak, and gone', 'even') - 0.1, -1.9, 52.5, 0, 3.4, 0, 28), (w('Small, weak, and gone', 'america') - 0.1, -1.88, 52.47, 0, 2.6, 0, 34))
    free((w('Small, weak, and gone', 'america') - 0.1, V(D0, 0.3, -16, 3.8), V(D0, 0.2, 0, 2.4)), (t1('Small, weak, and gone'), V(D0, 0.6, -15, 3.6), V(D0, 0.3, 0, 2.5)))
    orb((cut('And the rest of Europe'), 4, 50, 0, 14, 0, 28), (t1('And the rest of Europe'), 9.5, 44.0, 0, 8.6, 0, 50), (t1('They stand between'), 9.5, 44.6, 0, 8.0, 0, 53))
    orb((cut('Which country comes'), -90, 52, 0, 22, 0, 10), (t1('Most Canadian tornadoes'), -88, 51, 0, 17, 0, 14))
    orb((cut('But the deadliest tornado on record'), -88, 51, 0, 17, 0, 14), (t1('But the deadliest tornado on record'), 30, 40, 0, 34, 0, 4))
    # Bangladesh
    orb((cut('On April 26, 1989'), 90.0, 23.4, 0, 6.0, 0, 30), (t1('About 80,000'), 90.0, 23.7, 0, 4.6, 0, 34))
    orb((cut('And the recipe was'), 90.0, 23.7, 0, 4.6, 0, 34), (t1('Warm, wet air from the Bay'), 87.5, 22.5, 0, 10.5, 0, 34), (t1("Bangladesh's tornado"), 88, 22.5, 0, 11, 0, 30))
    orb((cut('Meanwhile, back in America'), 88, 22.5, 0, 14, 0, 20), (t1('Meanwhile, back in America'), -40, 35, 0, 34, 0, 4))
    # Dixie
    orb((cut('In 2018, two scientists'), -93, 37, 0, 14.5, 0, 18), (t1('And they rose'), -92, 36.5, 0, 12.5, 0, 22))
    orb((cut('This southern hot spot'), -89, 34.5, 0, 9.0, 0, 30), (t1('This southern hot spot'), -88.5, 34.0, 0, 8.2, 0, 32))
    orb((cut('The Great Plains are still'), -94, 36.5, 0, 12.5, 0, 22), (t1('The Great Plains are still'), -93, 36.0, 0, 12.0, 0, 24))
    free((cut('And tornadoes there are harder'), V(FP, 0, -24, 2.4), V(FP, 0, 0, 2.6)), (t1('They often come at night'), V(FP, 1.5, -20, 2.2), V(FP, 0.5, 0, 2.8)))
    orb((cut('On April 27, 2011'), -87.5, 34.5, 0, 10.5, 0, 30), (t1("It's the biggest tornado"), -86.5, 35.0, 0, 9.0, 0, 36))
    orb((cut('So how do you warn'), -86.5, 35.0, 0, 9.0, 0, 36), (t1('So how do you warn'), -87, 35, 0, 10.0, 0, 34))
    # warnings
    free((cut('Remember the stop'), V(MP, 0, -2.5, 12.5), V(MP, 0, 0.4, 0)), (t1('Remember the stop'), V(MP, 0.2, -2.2, 11.5), V(MP, 0.3, 0.4, 0)))
    free((cut('On March 20, 1948'), V(MP, 1.1, -1.6, 6.5), V(MP, 1.1, 0.0, 0)), (t1('The commanding general'), V(MP, 1.4, -1.6, 7.2), V(MP, 1.4, 0.0, 0)))
    free((cut('Two officers'), V(MP, 3.6, -1.6, 11.6), V(MP, 3.6, -0.3, 0)), (t1('Five days later'), V(MP, 3.6, -1.5, 11.2), V(MP, 3.6, -0.3, 0)))
    free((cut('That evening, a tornado hit'), V(MP, 0.9, -1.2, 4.4), V(MP, 0.95, 0.0, 0)), (t1('No one was killed'), V(MP, 0.9, -1.1, 4.0), V(MP, 0.95, 0.0, 0)))
    free((cut('It was the first official'), V(MP, 3.6, -1.8, 12.2), V(MP, 3.6, -0.3, 0)), (t1('It was the first official'), V(MP, 3.6, -1.6, 11.6), V(MP, 3.6, -0.3, 0)))
    orb((cut('Today, forecasters'), -96, 37, 0, 15, 0, 20), (t1('Today, forecasters'), -96, 37, 0, 13.5, 0, 24))
    orb((cut('Doppler radar'), -87.2, 33.2, 0, 3.6, 0, 40), (t1('Doppler radar'), -87.0, 33.4, 0, 3.0, 0, 44))
    orb((cut('The average tornado warning'), -95, 37, 0, 16, 0, 16), (t1('For the strongest'), -95, 37, 0, 15, 0, 16))
    free((cut("That's enough time"), V(EP, -12.0, -5.0, 1.6), V(EP, -12.0, 0, 0.8)), (t1("That's enough time"), V(EP, -12.0, -4.4, 1.5), V(EP, -12.0, 0, 0.8)))
    # ending
    orb((cut("Now I'd like to hear"), 0, 25, 0, 34, 0, 4), (t1("Now I'd like to hear"), -60, 35, 0, 33, 0, 4))
    orb((cut("Here's one last"), -80, 52, 0, 20, 0, 12), (t1("Here's one last"), -85, 52, 0, 16, 0, 14))
    free((cut('In 2017, scientists in Canada'), V(FP, 0, -1.0, 44), V(FP, 0, 0, 0)), (t1('They found tornado tracks'), V(FP, 0, -0.6, 30), V(FP, 0, 0, 0)))
    free((cut("Canada's average"), V(FP, 0, -0.6, 30), V(FP, 0, 0, 0)), (t1("That's about 40 extra"), V(FP, 0, -0.5, 34), V(FP, 0, 0, 0)))
    free((cut('The tornadoes were always'), V(FP, 0, -0.5, 34), V(FP, 0, 0, 0)), (DUR, V(FP, 0, -0.8, 48), V(FP, 0, 0, 0)))
else:  # Short B: Dixie Alley, portrait
    orb((0.0, -94, 36.5, 0, 17, 0, 18), (t1(CH[1]['text'][:12]), -93, 36.5, 0, 15, 0, 20))
SHOTS.sort(key=lambda s: s[1][0][0])
SHOT_T = [fr(s[1][0][0]) / FPS for s in SHOTS] + [DUR]
def shot_of(t):
    for i in range(len(SHOTS)):
        if SHOT_T[i] <= t < SHOT_T[i + 1]: return i
    return len(SHOTS) - 1
def wins(pred):  # windows of shots whose first key time satisfies pred(kind, keys)
    return [(SHOT_T[i], SHOT_T[i + 1]) for i, s in enumerate(SHOTS) if pred(s)]
def near(base): return lambda s: s[0] == 'free' and (s[1][0][2] - base).length < 100
GLOBE_W = wins(lambda s: s[0] == 'orb'); DIO_W = wins(near(D0)); MAP_W = wins(near(MP)); EF_W = wins(near(EP)); FOR_W = wins(near(FP))
def within(wl, a, b):  # clip window list to [a, b]
    return [(max(x, a), min(y, b)) for x, y in wl if min(y, b) > max(x, a)]

def cam_at(t):
    kind, keys = SHOTS[shot_of(t)]
    if t <= keys[0][0]: k0 = k1 = keys[0]
    else:
        k0 = k1 = keys[-1]
        for a, b in zip(keys, keys[1:]):
            if a[0] <= t <= b[0]: k0, k1 = a, b; break
    u = 0.0 if k1[0] == k0[0] else ss((t - k0[0]) / (k1[0] - k0[0]))
    if kind == 'orb':
        p = [k0[i] + (k1[i] - k0[i]) * u for i in range(1, 7)]
        lon, lat, alt, dist, hd, tl = p
        e, nn, up = east_north_up(lon, lat)
        h, tt = math.radians(hd), math.radians(tl)
        hor = nn * math.cos(h) + e * math.sin(h)
        b = up * math.cos(tt) - hor * math.sin(tt)
        T = sph(lon, lat, alt); pos = T + b * dist
        upv = up * math.sin(tt) + hor * math.cos(tt)
        return pos, look(pos, T, upv)
    pos = k0[1].lerp(k1[1], u); tgt = k0[2].lerp(k1[2], u)
    d = tgt - pos; upv = Vector((0, 1, 0)) if abs(d.normalized().z) > 0.97 else Vector((0, 0, 1))
    return pos, look(pos, tgt, upv)

# ---------------------------------------------------------------- camera, sun, world
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
cd = bpy.data.cameras.new('cam'); cd.lens = 35; cd.clip_start = 0.05; cd.clip_end = 400
if PORTRAIT: cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
else: cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.angle = math.radians(2.5); sun.rotation_mode = 'QUATERNION'
wd_ = bpy.data.worlds.new('w'); sc.world = wd_; wd_.use_nodes = True; bg = wd_.node_tree.nodes['Background']
NIGHT = within(FOR_W, 0, t1('They often come at night')) if PROJ == 'long' else []
def is_night(t): return any(a <= t < b for a, b in NIGHT)
for f in range(NF):
    t = f / FPS
    pos, rm = cam_at(t)
    cam.location = pos; cam.rotation_quaternion = rm.to_quaternion()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    r_, u_, b_ = rm.col[0], rm.col[1], rm.col[2]
    kind = SHOTS[shot_of(t)][0]
    Ld = (b_ * 0.45 + u_ * 0.75 - r_ * 0.55).normalized() if kind == 'orb' else Vector((-0.5, -0.6, 1.0)).normalized()
    sun.rotation_quaternion = Ld.to_track_quat('Z', 'Y'); sun.keyframe_insert('rotation_quaternion', frame=f)
# per-shot light (constant keys at shot starts)
def light_for(t):
    if is_night(t): return 0.25, (0.55, 0.65, 1.0), (0.025, 0.035, 0.06), 1.0
    return 3.6, (1.0, 0.97, 0.92), (0.56, 0.78, 0.95), 0.85
keys_t = sorted(set([0.0] + SHOT_T[:-1]))
for t in keys_t:
    e_, c_, b_c, b_s = light_for(t + 0.01); f = fr(t)
    sun.data.energy = e_; sun.data.color = c_; sun.data.keyframe_insert('energy', frame=f); sun.data.keyframe_insert('color', frame=f)
    bg.inputs[0].default_value = (*b_c, 1); bg.inputs[1].default_value = b_s
    bg.inputs[0].keyframe_insert('default_value', frame=f); bg.inputs[1].keyframe_insert('default_value', frame=f)
for idb in (sun.data, wd_.node_tree):
    for fc in idb.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
# lightning flashes in the night forest (world strength spikes)
if NIGHT:
    for tf in [w('They often come at night', 'night') + 0.15, t0('They often come at night') + 3.4]:
        for dt, v in [(-0.04, 1.0), (0.0, 7.0), (0.07, 2.0), (0.12, 5.0), (0.3, 1.0)]:
            bg.inputs[1].default_value = v; bg.inputs[1].keyframe_insert('default_value', frame=fr(tf + dt))

# ---------------------------------------------------------------- anchors for 2D overlays
ANCH = {}
def anchor(name, p): ANCH[name] = (Vector(p), None)
def anchor_g(name, lon, lat, alt=0.0): ANCH[name] = (sph(lon, lat, alt), unit(lon, lat))
TRI = json.load(open(os.path.join(A, 'tristate.json')))
RIDGE = [(-125.5, 59.0), (-121.5, 55.0), (-117.5, 51.5), (-114.5, 48.5), (-111.5, 45.5), (-109.0, 43.0), (-107.0, 40.0), (-106.0, 37.5), (-105.6, 35.2)]
PLAINS = [(-105, 49), (-97, 49), (-96.5, 44), (-96, 38), (-97.5, 32), (-100, 29.8), (-103, 31.5), (-104.5, 37), (-105, 43)]
SQ_C = (-1.55, 52.55); dla = 0.8993; dlo = dla / math.cos(math.radians(SQ_C[1]))
for i, (lo, la) in enumerate(RIDGE): anchor_g(f'rk{i}', lo + 4.0, la - 0.6, 0.15)
for i, (lo, la) in enumerate(PLAINS): anchor_g(f'pl{i}', lo, la, 0.05)
for i, (a, b) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]): anchor_g(f'sq{i}', SQ_C[0] + a * dlo / 2, SQ_C[1] + b * dla / 2, 0.06)
for nm, lo, la, al in [('us', -99, 39.5, 0.2), ('gulf', -90.5, 25.5, 0.02), ('rockies', -113, 47, 0.3), ('canada_r', -116, 55.5, 0.3), ('newmex', -106, 34.5, 0.3),
                       ('pac', -126, 42, 0.1), ('crest', -116, 42, 0.6), ('dry', -103, 39.5, 0.45), ('jet', -104, 41, 0.75), ('plains', -100, 40.5, 0.05),
                       ('storm', -98, 37.5, 0.5), ('eng', -1.6, 52.6, 0.12), ('ustw', -97, 39, 0.1), ('alps', 9.5, 46.4, 0.25), ('med', 8, 40.5, 0.05), ('north', 10, 53.0, 0.05),
                       ('low', -97, 33, 0.08), ('gcoast', -90, 30.5, 0.05), ('splains', -99, 34.5, 0.05), ('nplains', -99, 46, 0.05),
                       ('ellington', -90.99, 37.28, 0.03), ('petersburg', -87.33, 38.46, 0.03), ('mo', -91.8, 38.4, 0.03), ('il', -89.2, 39.3, 0.03), ('in', -86.6, 39.4, 0.03),
                       ('trimid', -89.2, 37.85, 0.03), ('nyc', -74.0, 40.71, 0.03), ('dc', -77.04, 38.9, 0.03), ('nycdc', -75.5, 39.8, 0.03),
                       ('moore', -97.5, 35.33, 0.02), ('moore0', -97.628, 35.284, 0.02), ('bham', -1.89, 52.47, 0.02), ('canada', -98, 56, 0.05),
                       ('prairies', -108, 51.5, 0.05), ('ontario', -82.5, 46.0, 0.05), ('quebec', -73.5, 47.5, 0.05),
                       ('manik', 90.0, 23.86, 0.02), ('bangla', 90.3, 24.2, 0.02), ('bay', 89.5, 19.0, 0.02), ('india', 82, 23.5, 0.3), ('aloft', 86, 27.5, 0.8),
                       ('tx', -99.5, 31.5, 0.03), ('ok', -97.5, 35.6, 0.03), ('co', -104.5, 39.0, 0.03), ('ms', -89.7, 32.7, 0.03), ('al', -86.8, 32.8, 0.03),
                       ('ar', -92.4, 34.9, 0.03), ('tn', -86.3, 35.8, 0.03), ('dixie', -88.5, 33.8, 0.03), ('gplains', -99.5, 38.5, 0.03),
                       ('se2011', -87.0, 34.3, 0.03), ('radar', -87.0, 33.4, 0.05), ('okc', -97.4, 35.4, 0.03)]:
    anchor_g(nm, lo, la, al)
# 1948 forecast sheet: right of the pins, fully clear of them (its four corners are anchors so the post gate can keep labels off it)
SH_X, SH_Y, SH_ROT = 6.5, -0.3, -4.0
def _shc(i):
    cx, cy = (-2.1, 2.1, 2.1, -2.1)[i], (2.7, 2.7, -2.7, -2.7)[i]; a = math.radians(SH_ROT)
    return V(MP, SH_X + cx * math.cos(a) - cy * math.sin(a), SH_Y + cx * math.sin(a) + cy * math.cos(a), 0.03)
for i in range(4): anchor(f'm_sq{i}', _shc(i))
for nm, p in [('d_low', V(D0, -2.5, -2.5, 0.6)), ('d_high', V(D0, -2.5, 0, 4.4)), ('d_tube', V(D0, 0, 0, 2.0)), ('d_lift', V(D0, 2.4, -1.0, 2.4)),
              ('d_rope', V(D0, -2.8, 1, 4.8)), ('d_wedge', V(D0, 2.6, 1.5, 5.6)), ('d_rope_b', V(D0, -2.8, 1, 0.3)), ('d_pitch', V(D0, -2.8, -1.4, 0.05)),
              ('d_cloud', V(D0, 0.3, 0.8, 4.6)), ('d_col', V(D0, 0.3, 0, 2.0)), ('d_ground', V(D0, 0.3, -0.6, 0.05)), ('d_lid', V(D0, -4.2, 0, 2.9)),
              ('m_base', V(MP, 1.11, -0.09, 0.1)), ('m_sheet', V(MP, SH_X, SH_Y, 0.05)), ('m_map', V(MP, 0, 0.4, 0)), ('m_1887', V(MP, -2.5, 0.2, 0.05)),
              ('m_base2', V(MP, 1.19, -0.05, 0.1)),
              ('e_mast', V(EP, -9.5, 0, 2.2))] + [(f'e_h{k}', V(EP, -6 + 3 * k, 0, 1.7)) for k in range(6)] + [('e_safe', V(EP, -12, 0, 1.0)),
              ('f_strip', V(FP, 0, 0, 0)), ('f_rain', V(FP, -2, 0, 3.0)), ('f_hill', V(FP, 6, 8, 2.0)), ('f_tree', V(FP, -4, -8, 1.0)), ('f_funnel', V(FP, 1.5, 6, 3.0))]:
    anchor(nm, p)

# optional time-warp (Shorts cut from this timeline): WARP=json with 'warp' = source time for every output frame
WARP = json.load(open(os.environ['WARP']))['warp'] if os.environ.get('WARP') else None
OUT_NF = len(WARP) if WARP else NF
def goto(k):
    if WARP is None: sc.frame_set(k); return
    x = WARP[k] * FPS; f = int(math.floor(x)); sc.frame_set(f, subframe=x - f)
def out_time(ts):  # source time -> first output time that reaches it
    if WARP is None: return ts
    for k, x in enumerate(WARP):
        if x >= ts - 1e-6: return k / FPS
    return OUT_NF / FPS
def export_cues(path):
    from bpy_extras.object_utils import world_to_camera_view
    sc.render.resolution_percentage = 100
    out = {n: [] for n in ANCH}
    for f in range(OUT_NF):
        goto(f); cp = cam.matrix_world.translation
        for n, (p, nrm) in ANCH.items():
            v = world_to_camera_view(sc, cam, p)
            ok = v.z > 0 and (nrm is None or nrm.dot(cp - p) > 0)
            out[n].append([round(v.x * W_, 1), round((1 - v.y) * H_, 1), 1 if ok else 0])
    shots = sorted(set(round(out_time(x), 4) for x in SHOT_T if WARP is None or WARP[0] - 0.01 <= x <= WARP[-1] + 0.01)) if WARP else SHOT_T
    if WARP: shots = sorted(set([0.0] + shots + [OUT_NF / FPS]))
    json.dump({'fps': FPS, 'duration': OUT_NF / FPS if WARP else DUR, 'frames': OUT_NF, 'size': [W_, H_], 'shots': shots,
               'kinds': [s[0] for s in SHOTS], 'anchors': out}, open(path, 'w'))
    print('cues', path, NF, len(SHOTS))
if MODE == 'cues':
    export_cues(argv[1] if len(argv) > 1 else 'cues.json'); sys.exit(0)

# ---------------------------------------------------------------- materials
ORANGE = (1.0, 0.32, 0.02); TAN = (0.85, 0.55, 0.22); BLUE = (0.05, 0.3, 1.0); COOL = (0.3, 0.65, 1.0); RED = (0.9, 0.05, 0.04); WHITE = (1, 1, 1)
def em_mat(name, col, strength=1.5, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    if alpha < 1:
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    else: nt.links.new(em.outputs[0], o.inputs[0])
    return m
def reveal_mat(name, col, t_on, t_full, strength=1.6, t_off=None):
    """emissive line revealed along its U from t_on to t_full (linear), optional fade out after t_off"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); uvm = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); Lk(uvm.outputs[0], sp.inputs[0])
    rv = N.new('ShaderNodeValue'); fv = N.new('ShaderNodeValue')
    gt = N.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; Lk(sp.outputs[0], gt.inputs[0]); Lk(rv.outputs[0], gt.inputs[1])
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; Lk(gt.outputs[0], mm.inputs[0]); Lk(fv.outputs[0], mm.inputs[1])
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    Lk(mm.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o.inputs[0])
    vkey(rv, lambda t: min(1.001, max(0.0, (t - t_on) / max(0.01, t_full - t_on)) * 1.001), t_on - 0.1, t_full + 0.1)
    vkey(fv, lambda t: 1.0 - (ramp(t, t_off, t_off + 0.8) if t_off else 0.0), (t_off or t_on) - 0.1, (t_off or t_on) + 1.0)
    return m
def line(name, pts_geo, radius, m, n=10, ring=8):
    o, tip, tdir = tube(name, pts_geo, radius, m, n=n, ring=ring, taper=False); return o, tip, tdir
def fade_key(m, t_in, t_out=None, d=0.5, node_alpha=None):
    """multiply a Principled material's alpha by a keyed fade"""
    p = m.node_tree.nodes['Principled BSDF']
    def a(t): return ramp(t, t_in, t_in + d) * (1 - (ramp(t, t_out, t_out + d) if t_out else 0))
    p.inputs['Alpha'].default_value = a(0); 
    for tt in [t_in - 0.05, t_in, t_in + d * 0.5, t_in + d] + ([t_out, t_out + d * 0.5, t_out + d] if t_out else []):
        p.inputs['Alpha'].default_value = a(tt); p.inputs['Alpha'].keyframe_insert('default_value', frame=fr(tt))

# ---------------------------------------------------------------- world: globe + relief patches
E0, E1 = 22.0, 55.0
REG = {'na': (-136, -54, 9, 63, 2), 'eu': (-14, 34, 33, 62, 2), 'sa': (78, 102, 14, 32, 1)}  # name: box, subsample
def build_world():
    gh = np.load(os.path.join(A, 'globe_h.npy'))
    lons = np.linspace(-180, 180, gh.shape[1]); lats = np.linspace(89.5, -89.5, gh.shape[0])
    LO, LA = np.meshgrid(lons, lats)
    keep = np.ones((gh.shape[0] - 1, gh.shape[1] - 1), bool)
    cl = (LO[:-1, :-1] + LO[1:, 1:]) / 2; ca = (LA[:-1, :-1] + LA[1:, 1:]) / 2
    for lo0, lo1, la0, la1, st in REG.values():
        keep &= ~((cl > lo0 + 0.6) & (cl < lo1 - 0.6) & (ca > la0 + 0.6) & (ca < la1 - 0.6))
    uv = np.stack([(LO + 180) / 360, (LA + 90) / 180], -1)
    me, U = grid_mesh('globe', lons, lats, R + gh * L.MPU * E0, uv, keep)
    new_obj('globe', me, [img_mat('globe', 'globe_col.jpg', 'globe_water.png')])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.022); at = bpy.context.object; at.name = 'atmo'
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new('atmo'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.55, 0.8, 1.0, 1); em.inputs[1].default_value = 2.2
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
    Lk(lw.outputs['Facing'], pw.inputs[0]); Lk(pw.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o.inputs[0])
    at.data.materials.append(m); at.visible_shadow = False
    patches = {}
    for nm, (lo0, lo1, la0, la1, st) in REG.items():
        h = np.load(os.path.join(A, f'{nm}_h.npy'))[::st, ::st]
        lons = np.linspace(lo0, lo1, h.shape[1]); lats = np.linspace(la1, la0, h.shape[0])
        LO, LA = np.meshgrid(lons, lats)
        uv = np.stack([(LO - lo0) / (lo1 - lo0), (LA - la0) / (la1 - la0)], -1)
        edge = np.minimum.reduce([LO - lo0, lo1 - LO, LA - la0, la1 - LA])
        fade = np.clip(edge / 4.0, 0, 1) ** 1.5
        base = R + 0.002 + h * L.MPU * E0
        me, U = grid_mesh(nm, lons, lats, base, uv)
        p = new_obj(nm, me, [img_mat(nm, f'{nm}_col.jpg', f'{nm}_water.png')])
        kb = set_key(p, 'boost', base + h * L.MPU * (E1 - E0) * fade, U)
        if nm == 'na': mask = np.clip((-101.5 - LO) / 4, 0, 1) * np.clip((LA - 30) / 4, 0, 1) * np.clip((-119 - LO) / -3 + 1, 0, 1)
        elif nm == 'eu': mask = np.clip(1 - np.hypot((LO - 10.5) / 6.5, (LA - 46.3) / 2.2), 0, 1) ** 0.7
        else: mask = np.zeros_like(LO)
        kr = set_key(p, 'rise', base + h * L.MPU * 45.0 * mask * fade, U)
        patches[nm] = (p, kb, kr)
    return patches

def decal(name, box, m, alt=0.012, n=(160, 100), drape=False):
    lo0, lo1, la0, la1 = box
    lons = np.linspace(lo0, lo1, n[0]); lats = np.linspace(la1, la0, n[1])
    LO, LA = np.meshgrid(lons, lats); uv = np.stack([(LO - lo0) / (lo1 - lo0), (LA - la0) / (la1 - la0)], -1)
    h = np.zeros_like(LO)
    if drape:   # lie on the relief (boosted North America patch: E1 plus half the Rockies rise), so high Plains never hide it
        h0 = np.pad(np.clip(np.load(os.path.join(A, 'na_h.npy')), 0, None), 2, mode='edge'); nh = h0[2:-2, 2:-2].copy()
        for dy_ in range(-2, 3):
            for dx_ in range(-2, 3): nh = np.maximum(nh, h0[2 + dy_:h0.shape[0] - 2 + dy_, 2 + dx_:h0.shape[1] - 2 + dx_])
        n0, n1, m0, m1 = REG['na'][:4]
        iy = np.clip(((m1 - LA) / (m1 - m0) * (nh.shape[0] - 1)).round().astype(int), 0, nh.shape[0] - 1)
        ix = np.clip(((LO - n0) / (n1 - n0) * (nh.shape[1] - 1)).round().astype(int), 0, nh.shape[1] - 1)
        mask = np.clip((-101.5 - LO) / 4, 0, 1) * np.clip((LA - 30) / 4, 0, 1) * np.clip((-119 - LO) / -3 + 1, 0, 1)
        h = nh[iy, ix] * L.MPU * (E1 + 22.5 * mask)
    me, U = grid_mesh(name, lons, lats, np.full(LO.shape, R + 0.002 + alt) + h, uv)
    o = new_obj(name, me, [m]); o.visible_shadow = False; return o
def img_decal_mat(name, img, t_in, t_out=None, d=0.8, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(A, img)); t.extension = 'CLIP'
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = strength; Lk(t.outputs[0], em.inputs[0])
    fv = N.new('ShaderNodeValue'); mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; Lk(t.outputs[1], mm.inputs[0]); Lk(fv.outputs[0], mm.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    Lk(mm.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o.inputs[0])
    fn = lambda tt: ramp(tt, t_in, t_in + d) * (1 - (ramp(tt, t_out, t_out + d) if t_out else 0))
    vkey(fv, fn, t_in - 0.1, t_in + d + 0.1)
    if t_out: vkey(fv, fn, t_out - 0.1, t_out + d + 0.1)
    return m

def gw(a, b): return within(GLOBE_W, a, b)
patches = build_world()
napatch, na_boost, na_rise = patches['na']; eupatch, eu_boost, eu_rise = patches['eu']
for nm in ('globe', 'atmo', 'na', 'eu', 'sa'): vis(bpy.data.objects[nm], GLOBE_W)

if PROJ == 'long':
    T_BOOST = t0('So why does it')
    def boost(t): return ramp(t, T_BOOST + 0.3, T_BOOST + 1.8) * (1 - ramp(t, cut('Start in the south') - 0.5, cut('Start in the south'))) + \
        ramp(t, t0('America does') + 0.3, t0('America does') + 1.8)
    key_fn(na_boost, 'value', boost, T_BOOST, T_BOOST + 2.0); key_fn(na_boost, 'value', boost, cut('Start in the south') - 0.6, cut('Start in the south') + 0.1)
    key_fn(na_boost, 'value', boost, t0('America does'), t0('America does') + 2.0)
    TR = w('Now look west', 'rocky')
    key_fn(na_rise, 'value', lambda t: ramp(t, TR, TR + 1.5) * (1 - 0.5 * ramp(t, t1('Air from the Pacific'), t1('Air from the Pacific') + 1.5)), TR - 0.2, t1('Air from the Pacific') + 1.7)
    TA = w('And the rest of Europe', 'alps')
    key_fn(eu_boost, 'value', lambda t: ramp(t, cut('And the rest of Europe'), cut('And the rest of Europe') + 1.4), cut('And the rest of Europe') - 0.1, cut('And the rest of Europe') + 1.5)
    key_fn(eu_rise, 'value', lambda t: ramp(t, TA, TA + 1.4), TA - 0.1, TA + 1.5)

    # ---- US piece with the real 2015 tornado starts (hook)
    PC = json.load(open(os.path.join(A, 'pieces.json')))
    usa = piece('usa', PC['usa'], 0.10, (1.0, 0.6, 0.08), step=2)
    TU = t1('So why does it')
    usa_s = lambda t: 1.0 - (0.10 + 0.07) / R * ramp(t, T_BOOST, T_BOOST + 1.2)
    key_fn(usa, 'scale', lambda t: (usa_s(t),) * 3, T_BOOST - 0.1, T_BOOST + 1.3)
    vis(usa, [(0, T_BOOST + 1.3)])
    dots = json.load(open(os.path.join(A, 'dots.json')))
    rng = np.random.default_rng(7)
    me = bpy.data.meshes.new('dots'); me.vertices.add(len(dots))
    me.vertices.foreach_set('co', np.array([list(sph(lo, la, 0.112)) for lo, la in dots], np.float32).ravel())
    t0s = np.where(rng.random(len(dots)) < 0.3, -1.0, rng.uniform(0.15, 3.6, len(dots))).astype(np.float32)
    at_ = me.attributes.new('t0', 'FLOAT', 'POINT'); at_.data.foreach_set('value', t0s)
    dmat = mat('dot', (0.9, 0.05, 0.05), 0.4, 1.2)
    ng, gi, go = gn_group('dots'); g = G(ng)
    m2p = g.N.new('GeometryNodeMeshToPoints'); g.L(gi.outputs[0], m2p.inputs[0])
    na_ = g.N.new('GeometryNodeInputNamedAttribute'); na_.data_type = 'FLOAT'; na_.inputs['Name'].default_value = 't0'
    tm = g.N.new('GeometryNodeInputSceneTime').outputs['Seconds']
    x = g.m('MULTIPLY', g.m('SUBTRACT', tm, na_.outputs['Attribute']), 5.0)
    sc_ = g.m('MULTIPLY', g.m('MINIMUM', g.m('MAXIMUM', x, 0), 1), g.m('ADD', 1, g.m('MULTIPLY', 0.6, g.m('SINE', g.m('MULTIPLY', g.m('MINIMUM', g.m('MAXIMUM', x, 0), 1), 3.1416)))))
    ico = g.N.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = 0.075; ico.inputs['Subdivisions'].default_value = 2
    ins = g.N.new('GeometryNodeInstanceOnPoints'); g.L(m2p.outputs[0], ins.inputs['Points']); g.L(ico.outputs['Mesh'], ins.inputs['Instance']); g.L(sc_, ins.inputs['Scale'])
    sm = g.N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = dmat; g.L(ins.outputs[0], sm.inputs['Geometry']); g.L(sm.outputs[0], go.inputs[0])
    do = new_obj('dots', me); md = do.modifiers.new('gn', 'NODES'); md.node_group = ng
    do.parent = usa; vis(do, [(0, T_BOOST + 1.3)])
    # same dots again for "1 in 1,000" (shown on the plain map, one EF5 dot picked out in post)
    me2 = me.copy(); d2 = new_obj('dots2', me2); d2.data.attributes['t0'].data.foreach_set('value', np.full(len(dots), -5.0, np.float32))
    md2 = d2.modifiers.new('gn', 'NODES'); md2.node_group = ng; vis(d2, gw(cut('Storms like that are rare'), t1('About 19 out of 20')))

    # ---- England piece + 100 km square + Birmingham
    eng = piece('eng', PC['eng'], 0.08, (0.92, 0.16, 0.2), step=1)
    TE = w("Here's the twist", 'england')
    key_fn(eng, 'scale', lambda t: ((1 - 0.09 / R) + 0.09 / R * pop(t, TE, 0.5),) * 3, TE - 0.2, TE + 0.8)
    TE0 = w("And here's the strangest", 'count')
    key_fn(eng, 'scale', lambda t: ((1 - 0.09 / R) + 0.09 / R * pop(t, TE0, 0.5),) * 3, TE0 - 0.2, TE0 + 0.8)
    vis(eng, gw(TE0 - 0.1, t1("And here's the strangest")) + gw(TE - 0.1, t1('In the United States, about 1.3')))
    TQ = t0('Picture a square')
    sq = [(SQ_C[0] + a * dlo / 2, SQ_C[1] + b * dla / 2, 0.1) for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]]
    sqo, _, _ = line('square', [p for k in range(4) for p in [sq[k], ((sq[k][0] + sq[k + 1][0]) / 2, (sq[k][1] + sq[k + 1][1]) / 2, 0.1)]] + [sq[4]], 0.012,
                     reveal_mat('square', WHITE, TQ + 0.3, TQ + 1.6, 2.5), n=3, ring=6)
    vis(sqo, gw(TQ, t1('In the United States, about 1.3')))
    TB = w('Small, weak, and gone', 'birmingham')
    bh, _, _ = line('bham', [(-1.93, 52.445, 0.02), (-1.89, 52.465, 0.02), (-1.845, 52.49, 0.02)], 0.006, reveal_mat('bham', RED, TB, TB + 1.4, 2.0), n=8)
    vis(bh, gw(TB - 0.3, w('Small, weak, and gone', 'america')))

    # ---- Gulf, Rockies, Pacific, jet (recipe)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1.0, fill_type='NGON'); gd = bpy.context.object; gd.name = 'gulfglow'
    def glow_mat(name, col, fn, t_a, t_b, strength=2.0):
        gm = bpy.data.materials.new(name); gm.use_nodes = True; nt = gm.node_tree; N = nt.nodes; Lk = nt.links.new
        for n in list(N): N.remove(n)
        o_ = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
        em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); gv = N.new('ShaderNodeValue')
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        Lk(tc.outputs['Object'], gr.inputs[0]); Lk(gr.outputs[1], mm.inputs[0]); Lk(gv.outputs[0], mm.inputs[1])
        Lk(mm.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o_.inputs[0])
        vkey(gv, fn, t_a, t_b, 2); return gm
    TG = t0('Start in the south')
    gd.data.materials.append(glow_mat('gulfglow', (1.0, 0.42, 0.1), lambda t: 0.75 * ramp(t, TG + 0.6, TG + 1.9) * (0.85 + 0.15 * math.sin(t * 4)), TG, t1('Winds carry its damp') + 0.5))
    gd.matrix_world = frame_at(-90.5, 25.3, 0.012) @ Matrix.Diagonal((7.5 * 0.1745, 4.2 * 0.1745, 1, 1)); gd.visible_shadow = False
    vis(gd, gw(TG, t1('Winds carry its damp')))
    GS = [[(-92, 24, 0.06), (-94, 28.5, 0.07), (-96.5, 32.5, 0.08), (-97.5, 36.5, 0.09), (-97, 40, 0.1)],
          [(-88, 24.5, 0.06), (-90.5, 29.5, 0.07), (-93, 33.5, 0.08), (-94.5, 37.5, 0.09)],
          [(-95.5, 23.5, 0.06), (-97.5, 27.5, 0.07), (-99.5, 31.5, 0.08), (-100, 35.5, 0.09), (-99.5, 39, 0.1)]]
    TW = w('Winds carry its damp', 'north')
    for i, pth in enumerate(GS):
        stream(f'gulf{i}', pth, 0.075, ORANGE, None, t0('Winds carry its damp') + i * 0.25, TW + 0.6 + i * 0.25, speed=0.9, dashes=9,
               wins=gw(t0('Winds carry its damp'), t1('Winds carry its damp')) + gw(cut('High above, the jet'), t1('High above, the jet')) + gw(cut('So they meet'), t1('So they meet')))
    steam_m = mat('steam', (1, 1, 1), 1.0, 0.6, alpha=0.55)
    st = fall('steam', 160, 9.0, 5.0, 0.55, 0.35, 0.05, steam_m, up=True); st.matrix_world = frame_at(-91, 26, 0.0, 1.0)
    vis(st, gw(TG + 1.2, t1('Winds carry its damp')))
    PAC = [[(-131, 42, 0.08), (-124.5, 42.2, 0.12), (-119, 42.4, 0.42), (-114.5, 42.0, 0.62), (-110, 41, 0.55), (-105, 40, 0.48), (-99, 39, 0.46), (-95, 38.5, 0.45)],
           [(-131, 46.5, 0.08), (-124.5, 46.5, 0.14), (-119, 46.2, 0.45), (-114.5, 45.5, 0.64), (-110, 44.3, 0.56), (-104.5, 42.8, 0.5), (-98, 41.6, 0.48)]]
    TP = t0('Air from the Pacific')
    for i, pth in enumerate(PAC):
        stream(f'pac{i}', pth, 0.085, COOL, TAN, TP + 0.2 + i * 0.3, t1('Air from the Pacific') - 0.6 + i * 0.3, speed=0.8, dashes=12, wins=gw(TP, t1('Air from the Pacific')))
    rain_m = mat('rain', (0.1, 0.4, 1.0), 0.3, 0.8)
    rn = fall('rain', 500, 5.0, 4.0, 0.55, 1.4, 0.02, rain_m, stretch=True); rn.matrix_world = frame_at(-120.5, 44, 0.05)
    vis(rn, gw(w('Air from the Pacific', 'climbs'), t1('Air from the Pacific')))
    JET = [(-135, 47, 0.85), (-124, 43, 0.85), (-112, 39.5, 0.85), (-101, 38.5, 0.85), (-90, 40.5, 0.85), (-80, 44, 0.85), (-70, 47, 0.85)]
    TJ = t0('High above, the jet')
    stream('jet', JET, 0.17, BLUE, (0.2, 0.55, 1.0), TJ + 0.3, w('High above, the jet', 'west') + 0.4, speed=3.2, dashes=16, wins=gw(TJ, t1('High above, the jet')) + gw(cut('So they meet'), t1('So they meet')), strength=1.3)
    # storm cells over the Plains
    TM = t0('So they meet head on')
    for i, (lo, la, dt) in enumerate([(-98.5, 36.5, 0.2), (-96.8, 38.8, 0.6), (-100.2, 34.2, 1.4), (-95.5, 35.2, 1.9), (-99.4, 39.8, 2.3)]):
        storm(f'cell{i}', frame_at(lo, la, 0.0, 0.27, i), 11 + i, TM + dt, 1.2, wins=gw(TM + dt, t1('So they meet head on')))

    # ---- spring: season decal (cold north / warm south, front moves north) with a jet-stream band on the front
    SP0, SP1 = t0('In spring, the warm'), t1('On the Gulf Coast')
    T_SP2 = w('On the Gulf Coast', 'in'); T_SP3 = w('On the Gulf Coast', 'northern')
    def front(t):
        return 30.0 + 4.5 * ramp(t, w('In spring, the warm', 'pushes'), w('In spring, the warm', 'pushes') + 3.0) + \
            2.5 * ramp(t, w('In spring, the warm', 'north'), t1('So tornado season') ) + 4.5 * ramp(t, T_SP3 - 0.4, T_SP3 + 1.5)
    sm_ = bpy.data.materials.new('season'); sm_.use_nodes = True; nt = sm_.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o_ = N.new('ShaderNodeOutputMaterial'); uvm = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); Lk(uvm.outputs[0], sp.inputs[0])
    fvn = N.new('ShaderNodeValue'); fvn.name = 'front'; avn = N.new('ShaderNodeValue'); avn.name = 'alpha'
    box = (-125, -66, 24, 50)
    def M(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: Lk(x, n.inputs[i])
        return n.outputs[0]
    lat = M('ADD', M('MULTIPLY', sp.outputs[1], box[3] - box[2]), box[2])
    dd = M('SUBTRACT', lat, fvn.outputs[0])
    warm = M('SUBTRACT', 1.0, M('MINIMUM', M('MAXIMUM', M('ADD', M('MULTIPLY', dd, 0.8), 0.5), 0), 1))
    band = M('MAXIMUM', M('SUBTRACT', 1.0, M('ABSOLUTE', M('MULTIPLY', M('SUBTRACT', dd, 2.0), 1.6))), 0)
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; Lk(warm, mixc.inputs[0])
    mixc.inputs[6].default_value = (0.35, 0.6, 1.0, 1); mixc.inputs[7].default_value = (1.0, 0.45, 0.1, 1)
    mixb = N.new('ShaderNodeMix'); mixb.data_type = 'RGBA'; Lk(band, mixb.inputs[0]); Lk(mixc.outputs[2], mixb.inputs[6]); mixb.inputs[7].default_value = (0.05, 0.25, 1.0, 1)
    em = N.new('ShaderNodeEmission'); Lk(mixb.outputs[2], em.inputs[0]); em.inputs[1].default_value = 1.4
    al = M('MULTIPLY', M('ADD', 0.42, M('MULTIPLY', band, 0.5)), avn.outputs[0])
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); Lk(al, mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o_.inputs[0])
    TS0 = t0('In winter, cold'); TS1 = t1('On the Gulf Coast')
    vkey(fvn, front, TS0, TS1 + 0.5, 1)
    vkey(avn, lambda t: ramp(t, TS0 + 0.2, TS0 + 1.2) * (1 - ramp(t, TS1 + 0.2, TS1 + 1.2)), TS0, TS1 + 1.4, 2)
    # mask the decal to the US lower 48 using the US piece outline baked into a texture would be ideal; a soft box keeps it simple
    sdec = decal('season', box, sm_, 0.03); vis(sdec, gw(TS0, TS1 + 1.3))

    # ---- Tri-State 1925 path + moving funnel + NYC-DC comparison
    TT0 = t0('In 1925, a single'); TT1 = t1('It crossed three')
    tri_h, _, _ = line('tri_hook', [(lo, la, 0.03) for lo, la in TRI], 0.014, reveal_mat('tri_hook', RED, TT0 + 0.5, TT1 - 0.5, 2.0), n=8)
    vis(tri_h, gw(TT0, TT1 + 0.1))
    TF0 = w('On March 18, 1925', 'touched'); TF1 = t1('For three and a half') - 0.4
    tri, _, _ = line('tri', [(lo, la, 0.03) for lo, la in TRI], 0.014, reveal_mat('tri', RED, TF0 + 0.4, TF1, 2.0), n=8)
    vis(tri, gw(TF0, t1('It remains the deadliest')))
    P = catmull([sph(lo, la, 0.0) for lo, la in TRI], 8); LL = [0]; [LL.append(LL[-1] + (P[i] - P[i - 1]).length) for i in range(1, len(P))]
    def along(u):
        s = u * LL[-1]
        for i in range(1, len(P)):
            if LL[i] >= s: k = (s - LL[i - 1]) / max(1e-9, LL[i] - LL[i - 1]); return P[i - 1].lerp(P[i], k)
        return P[-1]
    tfun = funnel('trifunnel', 0.34, 0.006, 0.06, (0.42, 0.42, 0.48), bend=0.4, alpha=0.95, seg=24, rows=24)
    tcl = storm('tricloud', Matrix.Translation((0, 0, 0.30)) @ Matrix.Diagonal((0.07, 0.07, 0.035, 1)), 77, -1, 0.1, anvil=1.6, tower=4, nanv=12, dark=True)
    troot = bpy.data.objects.new('troot', None); sc.collection.objects.link(troot); troot.rotation_mode = 'QUATERNION'
    tfun.parent = troot; tcl.parent = troot
    def tpos(t):
        if t < TF1 + 0.5: u = ramp(t, TF0 + 0.4, TF1) if t >= TF0 + 0.4 else 0.0
        else: u = 1.0
        return u
    for f in range(fr(TF0) - 1, fr(t1('Its path ran')) + 2):
        t = f / FPS; u = (t - (TF0 + 0.4)) / (TF1 - TF0 - 0.4); u = min(max(u, 0), 1)
        p = along(u); troot.location = p; troot.rotation_quaternion = p.normalized().to_track_quat('Z', 'Y')
        troot.keyframe_insert('location', frame=f); troot.keyframe_insert('rotation_quaternion', frame=f)
    key_fn(tfun, 'scale', lambda t: (max(0.001, ss((t - TF0) / 0.6)) * (1 - ss((t - TF1 - 0.2) / 0.6)) + 0.001,) * 3, TF0 - 0.1, TF1 + 1.0)
    spin(tfun, 5.0)
    vis(tfun, gw(TF0, TF1 + 1.0)); vis(tcl, gw(TF0 - 0.5, TF1 + 1.0))
    TN = w("That's roughly the drive", 'new')
    nd, _, _ = line('nycdc', [(-74.0, 40.71, 0.03), (-75.2, 40.0, 0.03), (-76.6, 39.29, 0.03), (-77.04, 38.9, 0.03)], 0.03, reveal_mat('nycdc', (1.0, 0.85, 0.1), TN + 0.3, TN + 2.0, 2.0), n=8)
    vis(nd, gw(TN, t1('That is still the record')))

    # ---- Moore 2013 (real SPC track)
    mo = json.load(open(os.path.join(A, 'moore.json'))); TMO = w('A real example', 'crossed')
    mtr, _, _ = line('moore', [(mo[0], mo[1], 0.01), ((mo[0] + mo[2]) / 2, (mo[1] + mo[3]) / 2 + 0.005, 0.01), (mo[2], mo[3], 0.01)], 0.006, reveal_mat('moore', RED, TMO, t1('A real example') - 0.3, 2.0), n=10)
    vis(mtr, gw(cut('A real example'), t1('The damage was so')))

    # ---- Canada glows, Bangladesh, Dixie decals, 2011 tracks, outlook, radar
    TC = w('Most Canadian tornadoes', 'prairies')
    for i, (lo, la, sx, sy) in enumerate([(-106, 51.5, 7.5, 3.2), (-82, 45.5, 4.5, 2.6), (-73.5, 46.6, 3.2, 1.8)]):
        tw_ = [TC, w('Most Canadian tornadoes', 'ontario'), w('Most Canadian tornadoes', 'quebec')][i]
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.0, fill_type='NGON'); cg = bpy.context.object; cg.name = f'cglow{i}'
        cg.data.materials.append(glow_mat(f'cglow{i}', (1.0, 0.3, 0.1), lambda t, a=tw_: 0.85 * ramp(t, a, a + 0.6), tw_ - 0.2, tw_ + 0.8, 2.4))
        cg.matrix_world = frame_at(lo, la, 0.03) @ Matrix.Diagonal((sx * 0.1745 * math.cos(math.radians(la)), sy * 0.1745, 1, 1)); cg.visible_shadow = False
        vis(cg, gw(tw_ - 0.2, t1('Most Canadian tornadoes')))
    TBg = w('On April 26, 1989', 'struck')
    pin_m = mat('pin', (0.9, 0.12, 0.1), 0.35, 0.3)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035); bp = bpy.context.object; bp.data.materials.append(pin_m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=0.09); bn = bpy.context.object; bn.data.materials.append(mat('steel', (0.8, 0.8, 0.82), 0.3, 0, metal=1))
    for o_, h in ((bp, 0.1), (bn, 0.05)):
        def lf(t, h=h): return sph(90.0, 23.86, h + 0.6 * (1 - ss((t - TBg) / 0.5)))
        key_fn(o_, 'location', lf, TBg - 0.2, TBg + 0.7); o_.rotation_mode = 'QUATERNION'; o_.rotation_quaternion = unit(90.0, 23.86).to_track_quat('Z', 'Y')
        vis(o_, gw(TBg - 0.1, t1('About 80,000')))
    TBR = t0('Warm, wet air from the Bay')
    SA_S = [([(89.0, 15.0, 0.06), (89.3, 18.5, 0.07), (89.8, 21.5, 0.08), (90.0, 24.0, 0.09)], ORANGE, None, w('Warm, wet air from the Bay', 'bay'), 0.08),
            ([(79.5, 23.0, 0.32), (83.0, 23.4, 0.36), (86.5, 23.7, 0.4), (89.5, 23.9, 0.42)], TAN, None, w('Warm, wet air from the Bay', 'india'), 0.08),
            ([(78.5, 27.8, 0.8), (84.0, 27.0, 0.8), (90.0, 26.0, 0.8), (97.0, 25.4, 0.8), (101.0, 25.2, 0.8)], BLUE, (0.2, 0.55, 1.0), w('Warm, wet air from the Bay', 'strong'), 0.12)]
    for i, (pth, c0_, c1_, ta, rad) in enumerate(SA_S):
        stream(f'sa{i}', pth, rad, c0_, c1_, ta - 0.2, ta + 1.2, speed=1.0 if i < 2 else 3.0, dashes=8, wins=gw(ta - 0.3, t1("Bangladesh's tornado")))
    DX = json.load(open(os.path.join(A, 'dixie.json')))['box']
    TD1 = w('Tornadoes fell', 'fell'); TD2 = w('And they rose', 'rose')
    for nm, img, ta in (('dx_dn', 'dixie_dn.png', TD1), ('dx_up', 'dixie_up.png', TD2)):
        dd_ = decal(nm, DX, img_decal_mat(nm, img, ta - 0.2, t1('The Great Plains are still') + 0.2, 0.9, 1.1), 0.012, n=(288, 192), drape=True)
        vis(dd_, gw(ta - 0.3, t1('The Great Plains are still') + 1.2))
    AP = json.load(open(os.path.join(A, 'apr2011.json')))
    T11a, T11b = w('On April 27, 2011', 'had') - 0.5, t1("That's almost nine every hour")
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV'); ton_l = bm.loops.layers.uv.new('T')
    for k, (slo, sla, elo, ela, tm_, mg) in enumerate(AP):
        hh = int(tm_[:2]) + int(tm_[3:5]) / 60 if ':' in tm_ else 12
        u = min(1, max(0, hh / 24.0))
        a_ = sph(slo, sla, 0.03); b_ = sph(elo, ela, 0.03)
        if (b_ - a_).length < 0.02: b_ = a_ + (b_ - a_).normalized() * 0.02 if (b_ - a_).length > 1e-6 else sph(slo + 0.15, sla + 0.08, 0.03)
        d = (b_ - a_).normalized(); s_ = a_.normalized().cross(d).normalized() * (0.006 + 0.003 * mg)
        vs = [bm.verts.new(a_ - s_), bm.verts.new(a_ + s_), bm.verts.new(b_ + s_), bm.verts.new(b_ - s_)]
        f_ = bm.faces.new(vs)
        for lp in f_.loops: lp[uvl].uv = (0, 0); lp[ton_l].uv = (u, mg)
    me = bpy.data.meshes.new('apr2011'); bm.to_mesh(me); bm.free()
    am = bpy.data.materials.new('apr2011'); am.use_nodes = True; nt = am.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o_ = N.new('ShaderNodeOutputMaterial'); um = N.new('ShaderNodeUVMap'); um.uv_map = 'T'; sp = N.new('ShaderNodeSeparateXYZ'); Lk(um.outputs[0], sp.inputs[0])
    cv = N.new('ShaderNodeValue'); lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; Lk(sp.outputs[0], lt.inputs[0]); Lk(cv.outputs[0], lt.inputs[1])
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (1.0, 0.12, 0.05, 1); em.inputs[1].default_value = 2.4
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); Lk(lt.outputs[0], mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o_.inputs[0])
    vkey(cv, lambda t: 1.01 * ramp(t, T11a, T11b) if t < T11b else 1.01, T11a - 0.1, T11b + 0.1)
    ao = new_obj('apr2011', me, [am]); ao.visible_shadow = False; vis(ao, gw(cut('On April 27, 2011'), t1('So how do you warn')))
    # SPC-style day outlook blobs (illustrative nested risk areas over the Plains)
    TO = t0('Today, forecasters')
    for i, (lo, la, sx, sy, col) in enumerate([(-96.5, 37.0, 9, 6, (0.35, 0.8, 0.35)), (-96.8, 37.0, 6, 4, (1.0, 0.85, 0.2)), (-97.0, 36.8, 3.2, 2.2, (1.0, 0.3, 0.2))]):
        bpy.ops.mesh.primitive_circle_add(vertices=72, radius=1.0, fill_type='NGON'); ob = bpy.context.object; ob.name = f'outlook{i}'
        ob.data.materials.append(em_mat(f'outlook{i}', col, 1.2, 0.45)); ob.matrix_world = frame_at(lo, la, 0.02 + 0.004 * i) @ Matrix.Diagonal((sx * 0.1745 * 0.8, sy * 0.1745, 1, 1))
        ob.visible_shadow = False; key_fn(ob, 'scale', lambda t, ob=ob, i=i: tuple(v * max(0.001, ss((t - TO - 0.5 - 0.4 * i) / 0.6)) for v in (sx * 0.1745 * 0.8, sy * 0.1745, 1)), TO, TO + 2.5)
        vis(ob, gw(TO, t1('Today, forecasters')))
    # radar sweep disc
    TRd = t0('Doppler radar')
    rm_ = bpy.data.materials.new('radar'); rm_.use_nodes = True; nt = rm_.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    o_ = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); spx = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], spx.inputs[0])
    def M(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: Lk(x, n.inputs[i])
        return n.outputs[0]
    ang = M('ARCTAN2', spx.outputs[1], spx.outputs[0]); sv = N.new('ShaderNodeValue')
    ph = M('FRACT', M('DIVIDE', M('SUBTRACT', M('ADD', ang, 3.1416), sv.outputs[0]), 6.2832))
    trail = M('POWER', ph, 6.0); rr = M('SQRT', M('ADD', M('MULTIPLY', spx.outputs[0], spx.outputs[0]), M('MULTIPLY', spx.outputs[1], spx.outputs[1])))
    rings = M('MULTIPLY', M('LESS_THAN', M('FRACT', M('MULTIPLY', rr, 4)), 0.03), 0.5)
    inside = M('LESS_THAN', rr, 1.0)
    a_ = M('MULTIPLY', M('MAXIMUM', M('MULTIPLY', trail, 0.75), rings), inside)
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.3, 1.0, 0.45, 1); em.inputs[1].default_value = 1.8
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); Lk(a_, mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2]); Lk(mx.outputs[0], o_.inputs[0])
    sv.outputs[0].default_value = 0; sv.outputs[0].keyframe_insert('default_value', frame=0)
    sv.outputs[0].default_value = 2.2 * 100; sv.outputs[0].keyframe_insert('default_value', frame=100 * FPS)
    lin_extrap(nt)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1.0, fill_type='NGON'); rd = bpy.context.object; rd.name = 'radar'; rd.data.materials.append(rm_)
    rd.matrix_world = frame_at(-87.6, 33.0, 0.04, 1.6); rd.visible_shadow = False; vis(rd, gw(TRd, t1('Doppler radar')))
    # velocity couplet (red/green) + debris ball
    for i, (dx, col) in enumerate([(-0.07, (0.1, 1.0, 0.2)), (0.07, (1.0, 0.1, 0.1))]):
        bpy.ops.mesh.primitive_circle_add(vertices=32, radius=1.0, fill_type='NGON'); cp_ = bpy.context.object; cp_.name = f'couplet{i}'
        cp_.data.materials.append(em_mat(f'couplet{i}', col, 2.0, 0.8)); cp_.matrix_world = frame_at(-87.0 + dx, 33.4, 0.05, 0.07); cp_.visible_shadow = False
        vis(cp_, gw(w('Doppler radar', 'spin'), t1('Doppler radar')))
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=1.0, fill_type='NGON'); db = bpy.context.object; db.name = 'debrisball'
    db.data.materials.append(em_mat('debrisball', (0.75, 0.2, 1.0), 2.2, 0.85)); db.matrix_world = frame_at(-87.0, 33.42, 0.055, 0.045); db.visible_shadow = False
    vis(db, gw(w('Doppler radar', 'debris'), t1('Doppler radar')))

# ---------------------------------------------------------------- prairie diorama (D0)
def dobj(o, wl=None): vis(o, wl if wl is not None else DIO_W); return o
def ground_disc(name, base, radius, cols, wl, soil=(0.42, 0.28, 0.18), hills=0.0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=radius, radius2=radius, depth=0.7); bm.normal_update()
    for f in bm.faces: f.material_index = 0 if f.normal.z > 0.5 else 1
    if hills:
        top = [f for f in bm.faces if f.normal.z > 0.5]
        bmesh.ops.subdivide_edges(bm, edges=list({e for f in top for e in f.edges}), cuts=24, use_grid_fill=True)
        for v in bm.verts:
            if v.co.z > 0.3:
                x, y = v.co.x, v.co.y; r = math.hypot(x, y) / radius
                v.co.z += hills * (0.5 + 0.5 * math.sin(x * 0.35) * math.cos(y * 0.28)) * max(0, (r - 0.15)) * 1.4
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    fm = bpy.data.materials.new(name + '_f'); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; Lk = nt.links.new
    p = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.9
    Lk(tc.outputs['Object'], vo.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (*cols[0], 1); cr.color_ramp.elements[1].color = (*cols[1], 1); cr.color_ramp.elements[1].position = 0.2
    for k, c in enumerate(cols[2:]):
        e = cr.color_ramp.elements.new(0.4 + 0.2 * k); e.color = (*c, 1)
    Lk(vo.outputs['Color'], cr.inputs[0]); Lk(cr.outputs[0], p.inputs['Base Color']); Lk(cr.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = 0.05; p.inputs['Roughness'].default_value = 0.95
    g_ = new_obj(name, me, [fm, mat(name + '_s', soil, 1.0, 0.05)]); g_.location = base + Vector((0, 0, -0.35)); vis(g_, wl); return g_
FIELD = [(0.45, 0.72, 0.25), (0.78, 0.74, 0.32), (0.36, 0.62, 0.22), (0.6, 0.78, 0.3), (0.86, 0.68, 0.3)]
wall = mat('wall', (0.96, 0.93, 0.86), 0.8, 0.1); roof = mat('roof', (0.75, 0.25, 0.2), 0.7, 0.08)
leaf = mat('leaf', (0.2, 0.52, 0.22), 0.9, 0.08); bark = mat('bark', (0.4, 0.27, 0.16), 0.9)
dm = mat('dust', (0.55, 0.42, 0.3), 1.0, 0.1)
if DIO_W:
    ground_disc('ground', D0, 6.5, FIELD, DIO_W)
    rng = np.random.default_rng(3)
    for k, (x, y) in enumerate([(-4.2, -2.6), (-1.4, -3.9), (3.6, -3.4), (4.6, 2.9), (-4.5, 2.6), (0.9, 4.4)]):
        bpy.ops.mesh.primitive_cube_add(size=1, location=V(D0, x, y, 0.16)); h = bpy.context.object; h.scale = (0.38, 0.28, 0.32); h.data.materials.append(wall); dobj(h)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.33, depth=0.22, location=V(D0, x, y, 0.43)); r_ = bpy.context.object; r_.rotation_euler.z = math.pi / 4; r_.scale = (1.15, 0.85, 1); r_.data.materials.append(roof); dobj(r_)
    for k in range(34):
        a = rng.uniform(0, 6.28); rr = rng.uniform(1.5, 6.0); x, y = math.cos(a) * rr, math.sin(a) * rr
        if abs(y + 1.8) < 0.5 or (abs(x + 2.8) < 1.4 and abs(y + 1.4) < 1.0): continue
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.2, depth=0.6, location=V(D0, x, y, 0.42)); c = bpy.context.object; c.data.materials.append(leaf); dobj(c)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.04, depth=0.2, location=V(D0, x, y, 0.1)); c = bpy.context.object; c.data.materials.append(bark); dobj(c)
    bpy.ops.mesh.primitive_cube_add(size=1, location=V(D0, 0, -1.8, 0.005)); rd_ = bpy.context.object; rd_.scale = (12.6, 0.35, 0.02); rd_.data.materials.append(mat('road', (0.35, 0.35, 0.38), 0.9)); dobj(rd_)

if PROJ == 'long':
    # setup: one tornado from cloud to ground (hook montage + "a tornado is...")
    W_SET = within(DIO_W, cut('A tornado is a spinning'), t1("That's about five times")) + within(DIO_W, cut('In the next few'), w('In the next few', 'how'))
    col_ = funnel('column', 3.9, 0.12, 0.95, (0.5, 0.5, 0.56), bend=0.35, alpha=0.95); col_.location = V(D0, 0.3, 0, 0); spin(col_, 2.4); vis(col_, W_SET)
    cv_ = vortex('coldebris', 600, 1.5, 0.25, 1.0, 3.0, 0.22, 0.03, dm, 0.5, 6, 0.9); cv_.location = V(D0, 0.3, 0, 0); vis(cv_, W_SET)
    storm('setdeck', Matrix.Translation(V(D0, 0.3, 0.6, 4.6 - 3.35 * 0.55)) @ Matrix.Diagonal((2.0, 1.5, 0.55, 1)), 52, -1, 0.1, anvil=2.6, wins=W_SET, dark=True, tower=0, nanv=60)
    # ingredients: low warm arrows, high dry arrows, lift arrow, high shear arrows
    def arrow_mesh(name, Lg, r, col, a=1.0):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=Lg * 0.7, matrix=Matrix.Translation((0, 0, Lg * 0.35)))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 2.4, radius2=0, depth=Lg * 0.35, matrix=Matrix.Translation((0, 0, Lg * 0.7 + Lg * 0.17)))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
        me.materials.append(mat(name, col, 0.5, 0.45)); return me
    lowA = arrow_mesh('lowA', 1.0, 0.08, ORANGE); dryA = arrow_mesh('dryA', 1.3, 0.09, TAN); highA = arrow_mesh('highA', 1.8, 0.13, BLUE); upA = arrow_mesh('upA', 2.2, 0.16, (1.0, 0.85, 0.2))
    def flowing(nm, me_, n, ta, tb, t_show, z, rot, axis, speed, span, rows, cols_, spread):
        for k in range(n):
            o = new_obj(f'{nm}{k}', me_); o.rotation_mode = 'XYZ'; o.rotation_euler = rot
            c0 = -span / 2 + (k % cols_) * span / cols_; r0 = -spread / 2 + (k // cols_) * spread / max(1, rows - 1)
            def lf(t, c0=c0, r0=r0):
                q = (c0 + speed * (t - ta) + span / 2) % span - span / 2
                return D0 + (Vector((r0, q, z)) if axis == 'y' else Vector((q, r0, z)))
            def ls(t, c0=c0, k=k):
                q = (c0 + speed * (t - ta) + span / 2) % span - span / 2; s = min(1, (span / 2 - abs(q)) / 1.0) * pop(t, t_show + k * 0.04); return (max(s, 0.001),) * 3
            key_fn(o, 'location', lf, ta, tb); key_fn(o, 'scale', ls, ta, tb); vis(o, [(ta, tb)])
    TI = cut('To build a big one'); TI1 = t1('And winds that change')
    flowing('ing_low', lowA, 9, TI, TI1, w('Warm, wet air near', 'warm'), 0.55, (-math.pi / 2, 0, 0), 'y', 0.55, 8, 3, 3, 6)
    flowing('ing_dry', dryA, 8, TI, TI1, w('Warm, wet air near', 'dry'), 2.9, (0, math.pi / 2, 0), 'x', 1.0, 10, 2, 4, 5)
    flowing('ing_high', highA, 8, w('And winds that change', 'winds') - 0.2, TI1, w('And winds that change', 'winds'), 4.4, (0, math.pi / 2, 0), 'x', 2.6, 10, 2, 4, 5)
    TL = w('Warm, wet air near', 'something')
    up_ = new_obj('lift', upA); up_.location = V(D0, 2.4, -1.0, 0.3)
    key_fn(up_, 'scale', lambda t: (max(0.001, pop(t, TL)),) * 3, TL - 0.1, TL + 0.5); vis(up_, [(TL - 0.05, TI1)])
    # the lid: dry warm layer over the damp air; a storm punches through it
    TLd = t0('That dry air slides'); TLb = w('Heat builds underneath', 'breaks'); TLe = t1('Heat builds underneath')
    W_LID = within(DIO_W, cut('That dry air slides'), TLe + 0.2)
    flowing('lid_low', lowA, 9, TLd - 0.2, TLe + 0.2, TLd, 0.55, (-math.pi / 2, 0, 0), 'y', 0.55, 8, 3, 3, 6)
    flowing('lid_dry', dryA, 8, TLd - 0.2, TLe + 0.2, TLd + 0.4, 3.35, (0, math.pi / 2, 0), 'x', 1.0, 10, 2, 4, 5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=6.2, depth=0.35, location=V(D0, 0, 0, 2.8)); lid = bpy.context.object; lid.name = 'lid'
    lm = mat('lid', (0.95, 0.65, 0.3), 0.9, 0.3, alpha=0.0); lid.data.materials.append(lm); lid.visible_shadow = False
    fade_key(lm, w('That dry air slides', 'high') - 0.2, TLb + 0.3, 0.7)
    for tt, a in [(w('That dry air slides', 'high') + 0.5, 0.55), (TLb + 0.3, 0.55), (TLb + 1.0, 0.0)]:
        lm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = a; lm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].keyframe_insert('default_value', frame=fr(tt))
    vis(lid, W_LID)
    # heat shimmer under the lid (rising warm dots) then the storm tower
    hm = mat('heat', (1.0, 0.5, 0.15), 0.6, 1.2, alpha=0.8)
    ht = fall('heat', 300, 10, 7, 2.4, 0.5, 0.035, hm, up=True, seed=8); ht.location = V(D0, 0, 0, 0.2)
    vis(ht, within(DIO_W, w('Heat builds underneath', 'heat'), TLb + 0.4))
    storm('lidstorm', Matrix.Translation(V(D0, 0.5, 0.8, 0.2)) @ Matrix.Scale(1.25, 4), 61, TLb - 0.2, 1.1, anvil=1.6, wins=within(DIO_W, TLb - 0.25, TLe + 0.2))
    # rolling tube -> tilted upright
    TR0 = t0('That change in wind'); TR1 = t1('That change in wind')
    TRt = w('That change in wind', 'tip'); TRs = w('That change in wind', 'spin')
    W_ROLL = within(DIO_W, cut('That change in wind'), TR1 + 0.2)
    flowing('roll_low', lowA, 9, TR0 - 0.2, TR1 + 0.2, TR0, 0.55, (-math.pi / 2, 0, 0), 'y', 0.55, 8, 3, 3, 6)
    flowing('roll_high', highA, 8, TR0 - 0.2, TR1 + 0.2, TR0, 4.3, (0, math.pi / 2, 0), 'x', 2.6, 10, 2, 4, 5)
    tube_m = mat('tube', (0.85, 0.92, 1.0), 0.5, 1.6)
    rt = vortex('rolltube', 700, 7.0, 0.75, 0.75, 5.0, 0.06, 0.05, tube_m, 0.35, 9, 1.0); rt.rotation_mode = 'XYZ'
    key_fn(rt, 'location', lambda t: D0 + Vector((-3.5 + 0.0, -3.5 + 1.2 * ramp(t, TRt, TRs), 2.1 + 0.2 * ramp(t, TRt, TRs))) + Vector((3.5, 0, 0)), TR0, TR1)
    key_fn(rt, 'rotation_euler', lambda t: (math.radians(-90 + 62 * ramp(t, TRt, TRs)), 0, 0), TR0, TR1)
    key_fn(rt, 'scale', lambda t: (max(0.001, ss((t - TR0 - 0.3) / 0.8)),) * 3, TR0, TR0 + 1.3)
    vis(rt, W_ROLL)
    storm('upcloud', Matrix.Translation(V(D0, 0.2, 2.5, 3.0)) @ Matrix.Scale(1.0, 4), 41, TRt - 0.3, 1.0, anvil=1.4, wins=within(DIO_W, TRt - 0.3, TR1 + 0.2))
    # England: thin rope next to a football pitch (100 m) ; then rope vs wedge
    TW0 = cut('So why do we never'); TWg = w('Small, weak, and gone', 'gone')
    W_ROPE = within(DIO_W, TW0, w('Small, weak, and gone', 'even')) + within(DIO_W, w('Small, weak, and gone', 'america') - 0.1, t1('Small, weak, and gone') + 0.2)
    rope = funnel('rope', 4.0, 0.05, 0.32, (0.78, 0.78, 0.84), bend=0.9, alpha=0.8, pw=2.6); rope.location = V(D0, -2.8, 1, 0); spin(rope, 3.0)
    key_fn(rope, 'scale', lambda t: (1 - ss((t - TWg) / 1.0) + 0.001, 1 - ss((t - TWg) / 1.0) + 0.001, 1.0 - 0.7 * ss((t - TWg) / 1.0)), TWg - 0.1, TWg + 1.2)
    key_fn(rope, 'scale', lambda t: (1.0, 1.0, 1.0), w('Small, weak, and gone', 'america') - 0.2, w('Small, weak, and gone', 'america'))
    vis(rope, W_ROPE)
    pm = bpy.data.materials.new('pitch'); pm.use_nodes = True; nt = pm.node_tree; N = nt.nodes; Lk = nt.links.new
    pb = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 3.5
    Lk(tc.outputs['UV'], wv.inputs[0]); cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (0.18, 0.55, 0.2, 1); cr.color_ramp.elements[1].color = (0.24, 0.66, 0.26, 1); cr.color_ramp.elements[1].position = 0.5
    Lk(wv.outputs[1], cr.inputs[0]); Lk(cr.outputs[0], pb.inputs['Base Color'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=V(D0, -2.8, -1.4, 0.012)); pitch = bpy.context.object; pitch.name = 'pitch'; pitch.scale = (0.32, 0.21, 1); pitch.data.materials.append(pm)
    vis(pitch, within(DIO_W, TW0, w('Small, weak, and gone', 'even')))
    bpy.ops.mesh.primitive_plane_add(size=1, location=V(D0, -2.8, -1.4, 0.016)); pl_ = bpy.context.object; pl_.scale = (0.33, 0.004, 1); pl_.data.materials.append(em_mat('pline', WHITE, 1.2)); vis(pl_, within(DIO_W, TW0, w('Small, weak, and gone', 'even')))
    wedge = funnel('wedge', 4.6, 0.95, 2.1, (0.42, 0.42, 0.48), bend=0.15, alpha=0.96, pw=1.6); wedge.location = V(D0, 2.6, 1.5, 0); spin(wedge, 1.6)
    W_WEDGE = within(DIO_W, w('Small, weak, and gone', 'america') - 0.1, t1('Small, weak, and gone') + 0.2)
    vis(wedge, W_WEDGE)
    wd = vortex('wedgedebris', 900, 1.8, 1.2, 2.6, 2.4, 0.18, 0.05, dm, 0.5, 4, 0.9); wd.location = V(D0, 2.6, 1.5, 0); vis(wd, W_WEDGE)
    storm('deck', Matrix.Translation(V(D0, 0.0, 2.0, 4.7 - 3.35 * 0.55)) @ Matrix.Diagonal((2.2, 1.6, 0.55, 1)), 50, -1, 0.1, anvil=2.6, wins=W_ROPE, dark=True, tower=0, nanv=60)

# ---------------------------------------------------------------- damage-scale street (EP): mast + EF0..EF5 houses + safe house
if EF_W:
    ground_disc('efground', EP, 15.5, [(0.5, 0.7, 0.32), (0.56, 0.74, 0.34), (0.47, 0.66, 0.3)], EF_W)
    bpy.ops.mesh.primitive_cube_add(size=1, location=V(EP, -1.5, -2.2, 0.005)); st_ = bpy.context.object; st_.scale = (28, 1.0, 0.02); st_.data.materials.append(mat('street', (0.33, 0.33, 0.36), 0.9)); vis(st_, EF_W)
    rng = np.random.default_rng(11)
    debris_m = mat('debris', (0.55, 0.45, 0.35), 0.9, 0.05)
    wall2 = mat('wall2', (0.93, 0.9, 0.82), 0.8, 0.08); roof2 = mat('roof2', (0.45, 0.25, 0.22), 0.7, 0.06); slab = mat('slab', (0.72, 0.72, 0.7), 0.9, 0.05)
    def box(nm, c, s, m, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = nm; o.scale = s; o.rotation_euler = rot; o.data.materials.append(m); vis(o, EF_W); return o
    def house(k, x, level):
        c = V(EP, x, 0, 0)
        box(f'slab{k}', c + Vector((0, 0, 0.04)), (1.9, 1.5, 0.08), slab)
        walls = [((0, -0.72, 0.55), (1.86, 0.06, 1.0)), ((0, 0.72, 0.55), (1.86, 0.06, 1.0)), ((-0.92, 0, 0.55), (0.06, 1.44, 1.0)), ((0.92, 0, 0.55), (0.06, 1.44, 1.0))]
        keepw = {0: 4, 1: 4, 2: 4, 3: 2, 4: 1, 5: 0}[level]
        for i, (p, s) in enumerate(walls[:keepw]):
            h = 1.0 if level < 3 else (0.8 if level == 3 else 0.45)
            box(f'w{k}{i}', c + Vector((p[0], p[1], 0.05 + h / 2)), (s[0], s[1], h), wall2)
        if level < 3:  # windows + door
            for wx in (-0.5, 0.45):
                box(f'win{k}{wx}', c + Vector((wx, -0.76, 0.6)), (0.3, 0.02, 0.28), mat(f'glass{k}{wx}', (0.25, 0.4, 0.55), 0.2, 0.05))
            box(f'door{k}', c + Vector((0.0, -0.76, 0.35)), (0.22, 0.02, 0.5), mat(f'door{k}', (0.35, 0.22, 0.15), 0.7))
        if level <= 1:  # pitched roof (EF0 missing shingle patches; EF1 roof partly peeled)
            for side in (-1, 1):
                if level == 1 and side == 1:
                    o = box(f'r{k}{side}', c + Vector((0, side * 0.42, 1.45)), (2.05, 0.92, 0.06), roof2, (math.radians(-side * 32 - 25), 0, 0)); o.location.z += 0.25; o.location.y += 0.25
                else:
                    o = box(f'r{k}{side}', c + Vector((0, side * 0.42, 1.3)), (2.05, 0.92, 0.06), roof2, (math.radians(-side * 32), 0, 0))
            if level == 0:
                for j in range(5):
                    box(f'sh{k}{j}', c + Vector((rng.uniform(-0.8, 0.8), -0.5, 1.37)), (0.16, 0.1, 0.065), slab, (math.radians(32), 0, 0))
        elif level == 2:
            box(f'rr{k}', c + Vector((0.3, 1.6, 0.06)), (1.4, 0.8, 0.06), roof2, (0.1, 0.05, 0.4))
        n_deb = {0: 2, 1: 8, 2: 18, 3: 35, 4: 55, 5: 70}[level]
        for j in range(n_deb):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.3, 1.4 + 0.25 * level)
            box(f'db{k}{j}', c + Vector((math.cos(a) * r, math.sin(a) * r + 0.6, 0.04)), (rng.uniform(0.08, 0.35), rng.uniform(0.04, 0.1), 0.03), debris_m if j % 3 else wall2, (0, 0, rng.uniform(0, 3.14)))
        # tree next to each house: full -> broken -> debarked stump
        tcx = c + Vector((1.25, 0.9, 0))
        if level <= 1:
            for z, r in ((0.95, 0.42), (1.3, 0.32)):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=tcx + Vector((0, 0, z))); o = bpy.context.object; o.data.materials.append(leaf); vis(o, EF_W)
        th = 1.2 if level <= 2 else (0.8 if level <= 3 else 0.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.06, depth=th, location=tcx + Vector((0, 0, th / 2))); o = bpy.context.object; o.data.materials.append(bark); vis(o, EF_W)
    for k in range(6): house(k, -6 + 3 * k, k)
    # intact house (safe-room shot) at x=-12
    c = V(EP, -12, 0, 0); box('safe_slab', c + Vector((0, 0, 0.04)), (1.9, 1.5, 0.08), slab)
    for i, (p, s) in enumerate([((0, 0.72, 0.55), (1.86, 0.06, 1.0)), ((-0.92, 0, 0.55), (0.06, 1.44, 1.0)), ((0.92, 0, 0.55), (0.06, 1.44, 1.0))]):
        box(f'sw{i}', c + Vector(p), s, wall2)
    box('sw_int', c + Vector((0.1, 0.25, 0.55)), (0.04, 0.9, 1.0), wall2); box('sw_int2', c + Vector((-0.4, -0.2, 0.55)), (1.0, 0.04, 1.0), wall2)
    box('safe_room', c + Vector((-0.4, 0.25, 0.09)), (0.95, 0.85, 0.02), mat('saferoom', (0.2, 0.75, 0.35), 0.6, 0.6))
    # anemometer mast that topples
    TMa = w('Tornadoes destroy the', 'destroy')
    mroot = bpy.data.objects.new('mast', None); sc.collection.objects.link(mroot); mroot.location = V(EP, -9.5, 0, 0); mroot.rotation_mode = 'XYZ'
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.035, depth=2.2, location=(0, 0, 1.1)); pole = bpy.context.object; pole.data.materials.append(mat('mast', (0.85, 0.85, 0.88), 0.3, 0, metal=1)); pole.parent = mroot
    for i in range(3):
        a = i * 2.094; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(math.cos(a) * 0.22, math.sin(a) * 0.22, 2.22)); cu = bpy.context.object; cu.data.materials.append(mat(f'cup{i}', (0.95, 0.95, 0.95), 0.4)); cu.parent = mroot
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.012, depth=0.22, location=(math.cos(a) * 0.11, math.sin(a) * 0.11, 2.22), rotation=(0, math.pi / 2, a)); ar_ = bpy.context.object; ar_.data.materials.append(pole.data.materials[0]); ar_.parent = mroot
    key_fn(mroot, 'rotation_euler', lambda t: (0, math.radians(84) * ss((t - TMa) / 0.9) ** 2, 0), TMa - 0.1, TMa + 1.0)
    for o in [mroot] + list(mroot.children): vis(o, EF_W)
    # gust streaks for the mast moment
    gm_ = mat('gust', (0.9, 0.95, 1.0), 0.5, 1.2, alpha=0.6)
    gs_ = fall('gust', 120, 0.3, 3.0, 2.4, 1.6, 0.02, gm_, seed=21, stretch=True); gs_.location = V(EP, -10.6, 0, 0.1); gs_.rotation_euler = (0, math.radians(90), 0)
    vis(gs_, within(EF_W, cut('Tornadoes destroy the'), TMa + 1.2))

# ---------------------------------------------------------------- 1887 / 1948 desk (MP)
if MAP_W:
    def mobj(o): vis(o, MAP_W); return o
    bpy.ops.mesh.primitive_plane_add(size=1, location=V(MP, 0, 0, -0.01)); desk = mobj(bpy.context.object); desk.scale = (40, 30, 1)
    wood = bpy.data.materials.new('wood'); wood.use_nodes = True; nt = wood.node_tree; N = nt.nodes; Lk = nt.links.new
    p = N['Principled BSDF']; wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.4; wv.inputs['Distortion'].default_value = 6
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.28, 0.15, 0.07, 1); cr.color_ramp.elements[1].color = (0.5, 0.3, 0.15, 1)
    Lk(wv.outputs[1], cr.inputs[0]); Lk(cr.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.55
    desk.data.materials.append(wood)
    bpy.ops.mesh.primitive_plane_add(size=1, location=MP); mp_ = mobj(bpy.context.object); mp_.scale = (12, 8, 1)
    mp_.data.materials.append(img_mat('map1948', 'map1948.jpg', None, 0.12))
    # 1887 order sheet (left), only in the 1887 shot
    bpy.ops.mesh.primitive_plane_add(size=1); s87 = bpy.context.object; s87.scale = (4.0, 5.2, 1); s87.rotation_euler.z = math.radians(5); s87.location = V(MP, -2.5, 0.2, 0.03)
    s87.data.materials.append(img_mat('order1887', 'order1887.jpg', None, 0.12)); vis(s87, within(MAP_W, cut('And there was no warning'), t1('He feared') + 0.2))
    bpy.ops.mesh.primitive_plane_add(size=1); sh = mobj(bpy.context.object); sh.scale = (4.2, 5.4, 1); sh.rotation_euler.z = math.radians(SH_ROT)
    sh.data.materials.append(img_mat('forecast', 'forecast.jpg', None, 0.12))
    TSh = w('Two officers', 'studied')
    key_fn(sh, 'location', lambda t: MP + Vector((SH_X + 10 * (1 - ss((t - TSh) / 0.9)), SH_Y, 0.02)), TSh - 0.3, TSh + 1.2)
    pin_m2 = mat('pin2', (0.9, 0.12, 0.1), 0.35, 0.3); pin_b = mat('pinb', (0.15, 0.35, 0.9), 0.35, 0.3); steel = mat('steel2', (0.8, 0.8, 0.82), 0.3, 0, metal=1)
    for nm, pm_, xy, tp in (('p1', pin_m2, (1.11, -0.09), w('On March 20, 1948', 'tore')), ('p2', pin_b, (1.19, -0.05), w('That evening, a tornado hit', 'hit'))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16); pn = mobj(bpy.context.object); pn.data.materials.append(pm_)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.5); nd_ = mobj(bpy.context.object); nd_.data.materials.append(steel)
        key_fn(pn, 'location', lambda t, xy=xy, tp=tp: MP + Vector((xy[0], xy[1], 0.5 + 4 * (1 - ss((t - tp) / 0.5)))), tp - 0.3, tp + 0.7)
        key_fn(nd_, 'location', lambda t, xy=xy, tp=tp: MP + Vector((xy[0], xy[1], 0.25 + 4 * (1 - ss((t - tp) / 0.5)))), tp - 0.3, tp + 0.7)
        if True:   # keep each pin hidden until it starts to fall (wide desk shots would show it hovering above the map)
            for o_ in (pn, nd_): key_fn(o_, 'scale', lambda t, tp=tp: (1, 1, 1) if t >= tp - 0.3 else (0, 0, 0), tp - 0.45, tp - 0.25)

# ---------------------------------------------------------------- forest (FP): night storm in Dixie Alley + satellite view of a hidden track (Canada)
if FOR_W:
    NIGHT_W = [x for x in FOR_W if is_night(x[0] + 0.01)]; SAT_W = [x for x in FOR_W if not is_night(x[0] + 0.01)]
    def hz(x, y):
        r = math.hypot(x, y); return 1.3 * (0.5 + 0.5 * math.sin(x * 0.31) * math.cos(y * 0.27)) * min(1.0, r / 8.0)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=100, location=FP); gf = bpy.context.object; gf.name = 'forestground'
    for v in gf.data.vertices: v.co.z = hz(v.co.x, v.co.y)
    gf.data.shade_smooth() if hasattr(gf.data, 'shade_smooth') else None
    fgm = bpy.data.materials.new('forestground'); fgm.use_nodes = True; nt = fgm.node_tree; N = nt.nodes; Lk = nt.links.new
    pb = N['Principled BSDF']; nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.16, 0.3, 0.14, 1); cr.color_ramp.elements[1].color = (0.3, 0.42, 0.2, 1)
    Lk(nz.outputs[0], cr.inputs[0]); Lk(cr.outputs[0], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.95
    gf.data.materials.append(fgm); vis(gf, FOR_W)
    # trees as GN instances on scattered points (standing, or felled along the track)
    rng = np.random.default_rng(5); n_t = 9000
    xs = rng.uniform(-34, 34, n_t); ys = rng.uniform(-34, 34, n_t)
    # tornado track: a gently curving strip across the forest (direction SW -> NE), 1.1 wide
    def track_d(x, y):
        yc = 0.35 * x + 1.6 * math.sin(x * 0.12); return abs(y - yc) / math.sqrt(1 + 0.35 ** 2)
    fell = np.array([track_d(x, y) < 1.1 and -24 < x < 22 for x, y in zip(xs, ys)])
    def inst(name, pts, me_src, rots, scl, m):
        me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', np.array(pts, np.float32).ravel())
        ra = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); ra.data.foreach_set('vector', np.array(rots, np.float32).ravel())
        sa_ = me.attributes.new('scl', 'FLOAT', 'POINT'); sa_.data.foreach_set('value', np.array(scl, np.float32))
        ng, gi, go = gn_group(name); g = G(ng)
        m2p = g.N.new('GeometryNodeMeshToPoints'); g.L(gi.outputs[0], m2p.inputs[0])
        oi = g.N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = me_src
        ins = g.N.new('GeometryNodeInstanceOnPoints'); g.L(m2p.outputs[0], ins.inputs['Points']); g.L(oi.outputs['Geometry'], ins.inputs['Instance'])
        r_ = g.N.new('GeometryNodeInputNamedAttribute'); r_.data_type = 'FLOAT_VECTOR'; r_.inputs['Name'].default_value = 'rot'; g.L(r_.outputs['Attribute'], ins.inputs['Rotation'])
        s_ = g.N.new('GeometryNodeInputNamedAttribute'); s_.data_type = 'FLOAT'; s_.inputs['Name'].default_value = 'scl'; g.L(s_.outputs['Attribute'], ins.inputs['Scale'])
        sm = g.N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = m
        rl = g.N.new('GeometryNodeRealizeInstances'); g.L(ins.outputs[0], rl.inputs[0]); g.L(rl.outputs[0], sm.inputs['Geometry']); g.L(sm.outputs[0], go.inputs[0])
        o = new_obj(name, me); md = o.modifiers.new('gn', 'NODES'); md.node_group = ng; vis(o, FOR_W); return o
    # source meshes (hidden): spruce = 3 stacked cones; log = cylinder lying along x
    bm = bmesh.new()
    for z, r, d in ((0.55, 0.42, 0.8), (0.95, 0.32, 0.7), (1.3, 0.2, 0.55)): bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=0, depth=d, matrix=Matrix.Translation((0, 0, z)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.05, radius2=0.05, depth=0.4, matrix=Matrix.Translation((0, 0, 0.2)))
    sme = bpy.data.meshes.new('spruce'); bm.to_mesh(sme); bm.free(); spr = new_obj('spruce_src', sme); spr.hide_render = True; spr.location = (0, 0, -500)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.05, radius2=0.04, depth=1.4, matrix=Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Translation((0, 0, 0.7)))
    lme = bpy.data.meshes.new('log'); bm.to_mesh(lme); bm.free(); lg = new_obj('log_src', lme); lg.hide_render = True; lg.location = (0, 0, -500)
    fm_ = mat('spruce', (0.12, 0.36, 0.17), 0.9, 0.05); lm_ = mat('log', (0.62, 0.5, 0.36), 0.9, 0.05)
    P1 = [(FP.x + x, FP.y + y, FP.z + hz(x, y)) for x, y, f in zip(xs, ys, fell) if not f]
    inst('trees', P1, spr, [(0, 0, rng.uniform(0, 6.28)) for _ in P1], [rng.uniform(0.7, 1.25) for _ in P1], fm_)
    P2 = [(FP.x + x, FP.y + y, FP.z + hz(x, y) + 0.05) for x, y, f in zip(xs, ys, fell) if f]
    inst('logs', P2, lg, [(0, 0, math.atan(0.35) + rng.normal(0, 0.25)) for _ in P2], [rng.uniform(0.7, 1.2) for _ in P2], lm_)
    # night storm: rain curtain, dark funnel moving fast behind the rain
    if NIGHT_W:
        rn2 = fall('nightrain', 2500, 26, 14, 7, 2.4, 0.012, mat('nrain', (0.7, 0.8, 1.0), 0.3, 0.6, alpha=0.7), stretch=True, seed=17); rn2.location = V(FP, 0, -8, 0); vis(rn2, NIGHT_W)
        nf = funnel('nightfunnel', 5.5, 0.25, 1.6, (0.12, 0.12, 0.15), bend=0.3, alpha=0.92); spin(nf, 2.0)
        TN0, TN1 = NIGHT_W[0][0], NIGHT_W[-1][1]
        key_fn(nf, 'location', lambda t: V(FP, -9 + 18 * (t - TN0) / max(1, TN1 - TN0), 7, hz(-9 + 18 * (t - TN0) / max(1, TN1 - TN0), 7)), TN0, TN1)
        vis(nf, NIGHT_W)
        storm('nightdeck', Matrix.Translation(V(FP, 0, 8, 6.5)) @ Matrix.Diagonal((7, 4, 0.9, 1)), 90, -1, 0.1, anvil=2.6, wins=NIGHT_W, dark=True, tower=0, nanv=90)

# ---------------------------------------------------------------- render settings
r = sc.render; r.engine = 'BLENDER_EEVEE_NEXT'; ee = sc.eevee
ee.taa_render_samples = int(os.environ.get('SAMPLES', '8'))
try:
    ee.use_shadows = True; ee.shadow_ray_count = 1; ee.shadow_step_count = 4
except Exception: pass
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.film_transparent = False
for m in bpy.data.materials:
    try: m.surface_render_method = 'BLENDED' if m.name.startswith(('atmo', 'lid', 'nrain', 'outlook', 'couplet', 'debrisball', 'radar', 'apr2011', 'season', 'dx_', 'gulfglow', 'cglow')) else m.surface_render_method
    except Exception: pass
OUTD = os.environ.get('FRAMES', 'frames'); os.makedirs(OUTD, exist_ok=True)
def render(f):
    goto(f); r.filepath = os.path.abspath(f'{OUTD}/f_{f:05d}.png'); bpy.ops.render.render(write_still=True)
    print('Saved', f, flush=True)
if MODE == 'frames':
    a, b = int(argv[1]), int(argv[2]); step = int(argv[3]) if len(argv) > 3 else 1
    for f in range(((a + step - 1) // step) * step, min(b, OUT_NF), step): render(f)
elif MODE == 'stills':
    for f in [int(x) for x in argv[1].split(',')]: render(f)
elif MODE == 'blend':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]))
