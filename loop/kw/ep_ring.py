import os
"""Kinda Wild Films NEW17 - she swallowed her best friend's 4-carat engagement ring (Adelaide, Australia, 15-18 Dec 2026).
Mon 21 Dec 2026 "Body Wild" slot.  Cast: Maya (HG f_young_hispanic, the woman who swallowed it) + Howard (doctor, HG m_old_caucasian).
Case: news.com.au (Naomi Kaplan, 18 Dec 2026) and PEOPLE via Yahoo (Gina Kalsi, 18 Dec 2026): Freya Yaxley put Samantha
O'Connell's 4-carat marquise ring in her mouth as a joke at girls' drinks, took a sip of wine and it slipped down; the X-ray
showed it near her pelvis; she used a kitchen sieve over the toilet; on Fri 18 Dec she had passed it and scrubbed it with dish soap.
Medicine: MedlinePlus "Foreign object - swallowed"; Deutsches Aerzteblatt 2012 (PMC3536040) "passes naturally in some 80 %".
Inside shots: kwanat (BodyParts3D gut + trunk skeleton fitted inside Maya), item='ring': a glowing gold band + marquise stone rides
the real gut centre line (stations 0 food-pipe top, 1 mid stomach, 2 ileocecal, 3 rectum top, 4 lower rectum).
19 Dec owner lesson (bottle grip): NO character holds or grips a prop anywhere.  Maya's hands rest in her lap (HG recorded sitting
idle clip, KW_HG_DESK=lap); Howard stands with free hands (no clipboard).  Facts: kindawild/new17_ring/facts.md.
Credit: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0.  Music: Kevin MacLeod, CC BY 4.0.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KW_HG_DESK', 'lap')
# gate 1 (20 Dec): standing free hands keep ONE finger curl / tilt (the search switched mid-shot: 16 deg finger jumps)
os.environ.setdefault('KW_HG_HANG_CURL', '0.3'); os.environ.setdefault('KW_HG_HANG_TILTS', '15')
import kwkit as KW
HERE = os.path.dirname(os.path.abspath(__file__))
ep = KW.Episode('ep_ring', injury="engagement ring",
                voice_lines=[l.strip() for l in open(os.path.join(HERE, 'ep_ring.txt')) if l.strip()],
                music='sneaky_snitch', gap=0.2)
ep.tts_say = {}
maya = ep.person('Maya', 'civilian', 'cast-maya', gender='f', age='young', race='hispanic', hair='short02', tee='red')
doc = ep.person('Howard', 'scientist', 'eatmore-sci', gender='m', age='old', race='caucasian', hair='short02')
L = ep.line
def W(i, w):
    try: return ep.word(i, w)
    except (ValueError, IndexError):
        ws = [x.strip("?.,!':").lower() for x in ep.lines_text[i].split()]
        k = w if isinstance(w, int) else (ws.index(w.strip("?.,!':").lower()) if w.strip("?.,!':").lower() in ws else len(ws) // 2)
        return round(L(i) + ep.vo_dur[i] * k / len(ws), 2)
def lab(t, at, dur=1.2, y=0.82, color='yellow', **k): return KW.fx.label(t, at=max(0.0, at), pos=(0.5, y), dur=max(0.4, dur), color=color, **k)
st = lambda face='neutral', **k: KW.pose('stand', at='studio.centre', face=face, **k)
desk = lambda face='neutral', **k: KW.pose('sit', at='desk', face=face, **k)
bed = lambda face='neutral', **k: KW.pose('sit', at='bed_sit', face=face, **{'left': 'lap', 'right': 'lap', **k})
DOC = lambda face='focus', **k: KW.pose('stand', at='studio.centre', face=face, **k)     # gate 1: bedside_r (stand_near) sank his shoes 40 mm
ep.sound(0.0, 'thud', 1.0); ep.sound(0.05, 'tick', 0.9)

# ---- shot starts from the vo.json word times ----------------------------------------------------------------------------------
T = dict(ring_hook=0.0, xray_hook=1.0, maya_gasp=W(0, 'engagement') - 0.1,
         maya_joke=L(1) - 0.1, maya_sip=W(1, 'put') - 0.1, xr_throat=W(1, 'some') - 0.1,
         xr_smooth=L(2) - 0.1, model_eso=W(2, 'food') - 0.1, model_int=W(2, 'intestines.') - 0.1,
         hos_xray=L(3) - 0.1, xr_pelvis=W(3, 'near') - 0.12,
         doc_most=L(4) - 0.1, doc_sharp=W(4, 'but') - 0.25, doc_tear=W(4, 'magnets') - 0.1,
         maya_sieve=L(5) - 0.1, maya_sieve2=W(5, 'kitchen') - 0.1, xr_out=W(5, 'three') - 0.12,
         maya_soap=L(6) - 0.1, loop_xray=W(6, 'back.') - 0.1)
def nx(name):
    ks = list(T); i = ks.index(name); return T[ks[i + 1]] if i + 1 < len(ks) else ep.duration
def dd(name): return nx(name) - T[name]
def rel(i, w, name): return W(i, w) - T[name]

# ---- the ring inside Maya (kwanat, BodyParts3D) ---------------------------------------------------------------------------------
ANAT = {}
HOOK_B = 3.15          # the X-ray in the news: down near her pelvis (sigmoid / top of the rectum)
def _anim(name, d):
    return {'ring_hook': [(0.0, {'bone': HOOK_B})], 'loop_xray': [(0.0, {'bone': HOOK_B})],
            'xray_hook': [(0.0, {'bone': HOOK_B})],
            'xr_throat': [(0.0, {'bone': 0.0}), (rel(1, 'slipped', 'xr_throat') - 0.05, {'bone': 0.0}), (d, {'bone': 0.3})],
            'xr_smooth': [(0.0, {'bone': 0.3}), (d, {'bone': 0.42})],
            'model_eso': [(0.0, {'bone': 0.42}), (d - 0.05, {'bone': 1.2})],
            'model_sto': [(0.0, {'bone': 0.9}), (d - 0.05, {'bone': 1.2})],
            'model_int': [(0.0, {'bone': 1.2}), (d - 0.05, {'bone': 2.7})],
            'xr_pelvis': [(0.0, {'bone': 2.95}), (d - 0.05, {'bone': HOOK_B})],
            'xr_out': [(0.0, {'bone': 3.2}), (d - 0.05, {'bone': 4.0})]}.get(name)
SIDE = lambda k=1.0, z=0.06: (-0.40 * k, -0.40 * k, z * k)       # HG: front-right 45 deg (the glass back edge reads jagged in profile)
ACAM = {'ring_hook': ('ring', (-0.08, -0.28, 0.05), 'ring', (-0.07, -0.25, 0.04), 50),     # gate 1 stills: the SIDE cam sat in the gut loops
        'xray_hook': ('gut', (0.06, -1.10, 0.06), 'gut', (0.04, -1.00, 0.05), 50),             # gate 1 stills: torso only, the label clear of her head
        'xr_throat': ('eso_mid', (-0.50, -0.66, 0.04), 'eso_mid', (-0.42, -0.62, 0.03), 50),
        'xr_smooth': ('eso_mid', (-0.18, -0.25, 0.02), 'eso_mid', (-0.16, -0.22, 0.01), 50),
        'model_eso': ('eso_mid', (-0.40, -0.62, 0.0), 'sto', (0.08, -0.70, 0.04), 50),
        
        'model_int': ('small', (0.06, -0.92, 0.03), 'small', (0.04, -0.85, 0.03), 50),
        'xr_pelvis': ('low+', (0.05, -0.66, 0.08), 'low+', (0.04, -0.58, 0.07), 50),
        'xr_out': ('colon', (0.05, -0.98, 0.05), 'ring', SIDE(0.9), 50),
        'loop_xray': ('ring', (-0.10, -0.34, 0.06), 'ring', (-0.08, -0.28, 0.05), 50)}
AHIDE = {'xray_hook': ('small',), 'ring_hook': ('small', 'pelvis'), 'loop_xray': ('small', 'pelvis'), 'xr_pelvis': ('small',), 'xr_out': ('small',)}      # the hook / loop look through to the ring (small-gut loops off)
def V3(v):
    from mathutils import Vector; return Vector(v)
def _tp(k):
    A = ANAT['a']
    if k == 'ring': return A.at(HOOK_B)[0]
    if k == 'low+': return A.P['low'] + V3((0, 0, 0.07))
    if k == 'trunk': return (A.P['eso_top'] + A.P['low']) / 2
    if k == 'eso_low': return A.P['eso_mid'].lerp(A.P['sto'], 0.5)
    return A.P[k]
def _ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _state(name, u, d):
    ks = _anim(name, d)
    if not ks: return None
    full = []; cur = {'bone': 0.0}
    for tk, kv in ks: cur = dict(cur, **kv); full.append((tk, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if u <= t1:
            x = _ease((u - t0) / max(1e-6, t1 - t0)); return {k: a[k] + (b[k] - a[k]) * x for k in a}
    return full[-1][1]
def build(rt):
    import bpy, kwanat
    ra = rt.actors[maya]; p = ra.p
    rt.reset(p); rt.rig_at(p, (0, 0, 0), 0); bpy.context.view_layer.update()
    ANAT['a'] = kwanat.Anat(rt, ra, item='ring'); rt.reset(p); bpy.context.view_layer.update()
    _dbg_reg()
    if not hasattr(rt, 'RIM'):     # final check 20 Dec: kwrun made its back-rim light on the 1st frame of each render process -> that frame rendered without it (darker x-ray, one-frame flicker every 6 frames)
        Ld = bpy.data.lights.new('kw_rim_back', 'AREA'); Ld.size = 0.7; Ld.color = (0.85, 0.93, 1.0)
        rt.RIM = bpy.data.objects.new('kw_rim_back', Ld); rt.S.collection.objects.link(rt.RIM); rt.RIM.hide_render = True
def _dbg_pre(*a_):
    import bpy
    S = bpy.context.scene; st = {}
    for o in S.objects:
        st['o:' + o.name] = (o.hide_render, o.visible_camera, o.visible_shadow, o.visible_diffuse, o.visible_glossy, o.visible_transmission, o.show_in_front, tuple(m.show_render for m in o.modifiers), tuple(round(x, 4) for x in o.matrix_world.translation), tuple(round(x, 3) for x in o.scale), round(getattr(o.data, 'energy', 0) or 0, 2), tuple(sl.material.name if sl.material else '-' for sl in o.material_slots), getattr(o, 'color', None) and tuple(round(x, 3) for x in o.color))
    for c in bpy.data.collections: st['c:' + c.name] = c.hide_render
    for m in bpy.data.materials:
        if m.users == 0: continue
        st['mb:' + m.name] = (getattr(m, 'blend_method', ''), getattr(m, 'surface_render_method', ''), m.use_backface_culling)
        if m.node_tree:
            for n in m.node_tree.nodes:
                for i in n.inputs:
                    v = getattr(i, 'default_value', None)
                    if v is None: continue
                    try: v = tuple(round(x, 4) for x in v)
                    except TypeError: v = round(v, 4) if isinstance(v, float) else v
                    st[f'm:{m.name}/{n.name}/{i.identifier}'] = v
    for vl in S.view_layers:
        def walk(lc):
            st['lc:' + lc.name] = (lc.exclude, lc.holdout, lc.indirect_only)
            for ch in lc.children: walk(ch)
        walk(vl.layer_collection)
    st['S:exp'] = round(S.view_settings.exposure, 4); st['S:look'] = S.view_settings.look; st['S:world'] = S.world.name if S.world else '-'
    if S.world and S.world.node_tree:
        for n in S.world.node_tree.nodes:
            for i in n.inputs:
                v = getattr(i, 'default_value', None)
                try: v = tuple(round(x, 4) for x in v)
                except TypeError: pass
                st[f'w:{n.name}/{i.identifier}'] = v
    for k in ('samples', 'max_bounces', 'transparent_max_bounces', 'transmission_bounces', 'use_denoising', 'film_transparent'):
        st['cy:' + k] = getattr(S.cycles, k, None)
    st['film'] = S.render.film_transparent
    pv = ANAT.get('dbg')
    if pv is None: print('hg_motion DBGST first', S.frame_current, len(st))
    else:
        d = [k for k in set(st) | set(pv) if st.get(k) != pv.get(k)]
        print('hg_motion DBGST', S.frame_current, 'diffs', len(d))
        for k in sorted(d)[:45]: print('hg_motion DBGD', str(k)[:90], str(pv.get(k))[:120], '->', str(st.get(k))[:120])
    ANAT['dbg'] = st
def _dbg_reg():
    import bpy
    if _dbg_pre not in bpy.app.handlers.render_pre: bpy.app.handlers.render_pre.append(_dbg_pre)
ep.build_hook = build
def frame_hook(rt, t):
    import bpy
    sh = ep.shot_at(t); A = ANAT['a']; on = sh.set == 'xray'
    if on:
        c_ = bpy.data.collections.get('kw_xray_Maya')
        if c_ is not None:
            for o in c_.all_objects:
                if not o.hide_render: o.hide_render = True
    A.show(on)
    _cloth_glass(rt, on, maya in sh.cast)
    st_ = _state(sh.name, t - sh.t, sh.length) if on else None
    A.set(trail=0.0, hide=AHIDE.get(sh.name, ()), **(st_ or {'bone': 0.0}))
    rt.CAM.data.dof.use_dof = not on          # x-ray scans read flat: no blur on the near labels
ep.frame_hook = frame_hook
CLOTH = {}
def _cloth_glass(rt, on, incast=True):
    """the HG cast body has no torso / hips under the tee and trousers, so in her x-ray the clothes become the glass shell"""
    import bpy
    ra = rt.actors[maya]; p = ra.p
    if getattr(p, 'hg', None) is None: return
    bd = rt.FX.bodies.get(maya)
    if bd is None: return
    if 'objs' not in CLOTH:
        skip = ('HG_Body', 'HG_Eye', 'HG_Teeth', 'HG_Tongue')
        CLOTH['objs'] = [o for o in p.hg.meshes if not o.name.startswith(skip) and not any(k in o.name.lower() for k in ('hair', 'brow', 'lash', 'shoe', 'sock', 'beard'))]
        CLOTH['mats'] = {o: [sl.material for sl in o.material_slots] for o in CLOTH['objs']}
        print('CLOTH glass', [o.name for o in CLOTH['objs']])
    for o in CLOTH['objs']:
        for i, sl in enumerate(o.material_slots):
            m = bd.xmat if on else CLOTH['mats'][o][i]
            if sl.material is not m: sl.material = m
        if on and o.hide_render: o.hide_render = False; CLOTH.setdefault('forced', set()).add(o)
        elif not on and o in CLOTH.get('forced', ()):
            if o.hide_render != (not incast): o.hide_render = not incast
def cam_fn(rt, t):
    sh = ep.shot_at(t); cf = ACAM.get(sh.name)
    if cf is None:
        ep.cam_fn = None
        try: return rt.cam_eval(sh, t - sh.t)
        finally: ep.cam_fn = cam_fn
    import bpy; bpy.context.view_layer.update()
    A = ANAT['a']; x = _ease((t - sh.t) / sh.length) * 0.4 + 0.6 * (t - sh.t) / sh.length
    tg = _tp(cf[0]).lerp(_tp(cf[2]), x); of = V3(cf[1]).lerp(V3(cf[3]), x)
    F = A.frame(); pos = F @ (tg + of); tw = F @ tg
    return pos, tw, V3((0, 0, 1)), float(cf[4]), 64.0, tw
ep.cam_fn = cam_fn
XR_ORG = ['esophagus', 'stomach', 'intestines', 'rectum']
def xs(name, fx, face='neutral', cam=None):
    ep.shot(T[name], name, set='xray', xray=maya, organs=['stomach'], cast={maya: st(face)}, fx=list(fx),
            cam=cam or KW.cam.xray(maya, 'intestines', view='front', dist=0.6))
FACE = lambda **k: KW.cam.face(maya, **dict(dict(side=-18, push=0.08, aim=(0, 0, 0.06)), **k))
CMED = lambda **k: KW.cam.medium(maya, **dict(dict(side=-20, push=0.06, dist=0.60, aim=(0, 0, 0.14)), **k))   # final-render check: FACE put the 0.78 caption on her mouth
MED = lambda **k: KW.cam.medium(maya, **dict(dict(side=-24, push=0.06, dist=0.78, aim=(0, 0, 0.14)), **k))

# ---- 1 HOOK: x-ray, the ring glows down near her pelvis -> her whole torso -> her face (shock) ----------------------------------
xs('ring_hook', [lab('4 CARATS', 0.0, dd('ring_hook') - 0.05)])
xs('xray_hook', [lab("FRIEND'S RING", 0.05, dd('xray_hook') - 0.1)])
t = T['maya_gasp']; ep.shot(t, 'maya_gasp', set='room', cast={maya: desk('surprise', act=KW.act.gasp(at=0.05))},
                            fx=[lab('SWALLOWED', 0.05, dd('maya_gasp') - 0.1, y=0.90, color='red')], cam=CMED())
# ---- 2: a joke at drinks, in her mouth, a sip of wine, it slipped down -------------------------------------------------------
t = T['maya_joke']; ep.shot(t, 'maya_joke', set='room', cast={maya: desk('laugh')},
                             fx=[lab('JUST A JOKE', 0.05, dd('maya_joke') - 0.1, y=0.90)], cam=MED())
t = T['maya_sip']; ep.shot(t, 'maya_sip', set='room', cast={maya: desk('smile')},
                           fx=[lab('IN HER MOUTH', 0.05, dd('maya_sip') - 0.1, y=0.90)], cam=CMED(side=20))
ts_ = rel(1, 'slipped', 'xr_throat')
xs('xr_throat', [lab('SIP OF WINE', 0.05, ts_ - 0.15), lab('GULP', ts_ - 0.05, dd('xr_throat') - ts_, color='red')])
ep.sound(T['xr_throat'] + ts_, 'tick', 0.9)
# ---- 3: small and smooth: food pipe, stomach, intestines ------------------------------------------------------------------------
xs('xr_smooth', [lab('SMALL + SMOOTH', 0.05, dd('xr_smooth') - 0.1)])
tso = rel(2, 'stomach', 'model_eso')
xs('model_eso', [lab('FOOD PIPE', 0.05, tso - 0.15), lab('STOMACH', tso - 0.05, dd('model_eso') - tso - 0.1)])
xs('model_int', [lab('INTESTINES', 0.05, dd('model_int') - 0.15)])
# ---- 4: hospital X-ray: down near her pelvis --------------------------------------------------------------------------------------
t = T['hos_xray']; ep.shot(t, 'hos_xray', set='hospital', cast={maya: bed('worry')},
                           fx=[lab('X-RAY', 0.05, dd('hos_xray') - 0.1)], cam=KW.cam.medium(maya, side=-18, push=0.06, dist=0.8, aim=(0, 0, 0.14)))
xs('xr_pelvis', [lab('NEAR HER PELVIS', 0.05, dd('xr_pelvis') - 0.1)])
# ---- 5: Howard: most pass in about a week; sharp things, batteries, magnets can tear or burn the gut ------------------------------
t = T['doc_most']; ep.shot(t, 'doc_most', set='studio', cast={doc: DOC('talk')},
                           fx=[lab('MOST PASS', 0.05, rel(4, 'within', 'doc_most') - 0.15, color='green'), lab('WITHIN A WEEK', rel(4, 'within', 'doc_most') - 0.05, dd('doc_most') - rel(4, 'within', 'doc_most'), color='green')],
                           cam=KW.cam.medium(doc, side=16, push=0.06, dist=0.8, aim=(0, 0, 0.14)))
t = T['doc_sharp']; tb = rel(4, 'batteries', 'doc_sharp'); tm = rel(4, 'magnets', 'doc_sharp')
ep.shot(t, 'doc_sharp', set='studio', cast={doc: DOC('focus')},
        fx=[lab('SHARP', rel(4, 'sharp', 'doc_sharp') - 0.1, tb - rel(4, 'sharp', 'doc_sharp') - 0.05, y=0.92, color='red'), lab('BATTERIES', tb - 0.05, dd('doc_sharp') - tb - 0.05, y=0.92, color='red')
],
        cam=KW.cam.medium(doc, side=14, push=0.06, dist=0.62, aim=(0, 0, 0.14)))
t = T['doc_tear']; ep.shot(t, 'doc_tear', set='studio', cast={doc: DOC('talk')},
                           fx=[lab('MAGNETS', 0.05, rel(4, 'can', 'doc_tear') - 0.1, color='red'), lab('TEAR OR BURN', rel(4, 'can', 'doc_tear'), dd('doc_tear') - rel(4, 'can', 'doc_tear') - 0.1, color='red')], cam=KW.cam.medium(doc, side=-14, push=0.06, dist=0.9, aim=(0, 0, 0.12)))
# ---- 6: a kitchen sieve on every toilet trip; three days later, out it came ---------------------------------------------------
t = T['maya_sieve']; ep.shot(t, 'maya_sieve', set='room', cast={maya: desk('disgust')},
                             fx=[lab('EVERY TOILET TRIP', 0.05, dd('maya_sieve') - 0.1, y=0.90)], cam=MED(side=20))
t = T['maya_sieve2']; ep.shot(t, 'maya_sieve2', set='room', cast={maya: desk('disgust')},
                              fx=[lab('KITCHEN SIEVE', 0.05, dd('maya_sieve2') - 0.1, y=0.90)], cam=CMED(side=-16))
xs('xr_out', [lab('3 DAYS', 0.05, dd('xr_out') - 0.1, color='green')])
# ---- 7: scrubbed with dish soap and handed back -> loop to the frame-0 x-ray ---------------------------------------------------
t = T['maya_soap']; ep.shot(t, 'maya_soap', set='room', cast={maya: desk('relief')},
                            fx=[lab('DISH SOAP', 0.05, dd('maya_soap') - 0.1, y=0.90, color='green')], cam=CMED(side=16))
xs('loop_xray', [], cam=KW.cam.loop())
ep.cap_loop = 0.25

def _fd(c):
    fo = c.data.dof.focus_object
    return -(c.matrix_world.inverted() @ fo.matrix_world.translation).z if fo else c.data.dof.focus_distance
def _ldk(f):     # labels just in front of the focus plane; x-ray labels 7.5 cm from the lens, in front of all glass
    import bpy; c = bpy.context.scene.camera
    if c is None: return None
    for o in bpy.data.objects:
        q = o
        while q is not None and not q.name.startswith('KW Label'): q = q.parent
        if q is not None and o.visible_shadow: o.visible_shadow = False
    sh_ = ep.shot_at(f / 24.0); xr_ = sh_.set == 'xray'
    for m_ in bpy.data.materials:
        if m_.name.startswith('KW label | candy lacquer') and m_.node_tree:
            for n_ in m_.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED':
                    n_.inputs['Emission Color'].default_value = n_.inputs['Base Color'].default_value
                    n_.inputs['Emission Strength'].default_value = 0.8 if xr_ else 0.055
    if xr_: return 0.075
    d = _fd(c); return d - min(0.05, 0.1 * d)
ep.label_dk = _ldk
ep.label_outline = True; ep.label_maxw = 860
ep.counter_dk = True
ep.waive = {"HOOK frame-0 shot shows a person": "frame 0 = her x-ray lower torso: the glowing 4-carat ring down near her pelvis (the person is a see-through scan, no face)"}
ep.run()
