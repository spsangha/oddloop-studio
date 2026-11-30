"""Tee comparison for the Ben body test (test branch only; acts on the in-memory scene, saves nothing).
(c) fold_tee: our tee + CC0 Poly Haven cotton_jersey height (real-size box projection) + soft procedural folds + slightly looser sleeves
(b) stock_top: the HG top from the Howard cast slot, refitted to Ben's body (same HG topology) and recoloured teal
"""
import os, math, urllib.request
import numpy as np
import bpy
from mathutils import Vector as V
from mathutils.kdtree import KDTree
import heads_hg as HGH
log = lambda *a: print('Saved-' + ' '.join(str(x) for x in a), flush=True)
JERSEY = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/cotton_jersey/cotton_jersey_disp_1k.jpg'   # CC0, 26.4 cm tile
JERSEY_M = 0.264


def mat_diag(o):
    for m in o.data.materials:
        if m and m.use_nodes:
            log('tee mat', o.name, m.name, sorted({(n.type, getattr(getattr(n, 'image', None), 'name', '')) for n in m.node_tree.nodes})[:30])


def _bsdf_normal_chain(m, height_socket_fn):
    nt = m.node_tree; N, L = nt.nodes, nt.links
    bs = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None: return False
    prev = bs.inputs['Normal'].links[0].from_socket if bs.inputs['Normal'].links else None
    for h, strength, dist in height_socket_fn(nt):
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
        L.new(h, bp.inputs['Height'])
        if prev is not None: L.new(prev, bp.inputs['Normal'])
        prev = bp.outputs['Normal']
    L.new(prev, bs.inputs['Normal']); return True


def fold_tee(G, sleeve_mm=3.0):
    tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
    if tee is None: return
    path = '/tmp/kw_cotton_jersey_disp_1k.jpg'
    try:
        if not os.path.exists(path): urllib.request.urlretrieve(JERSEY, path)
        img = bpy.data.images.load(path); img.colorspace_settings.name = 'Non-Color'
    except Exception as e: img = None; log('jersey download failed', repr(e))
    def heights(nt):
        N, L = nt.nodes, nt.links; tc = N.new('ShaderNodeTexCoord'); out = []
        if img is not None:
            mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / JERSEY_M,) * 3; L.new(tc.outputs['Object'], mp.inputs['Vector'])
            it = N.new('ShaderNodeTexImage'); it.image = img; it.projection = 'BOX'; it.projection_blend = 0.3; L.new(mp.outputs['Vector'], it.inputs['Vector'])
            out.append((it.outputs['Color'], 0.35, 0.0006))
        # folds: soft horizontal ripples (stretched noise, object space), strongest at the waist and under the arms
        mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (5.0, 5.0, 16.0); L.new(tc.outputs['Object'], mp2.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 3.0; nz.inputs['Distortion'].default_value = 0.6
        L.new(mp2.outputs['Vector'], nz.inputs['Vector']); out.append((nz.outputs['Fac'], 0.3, 0.006))
        return out
    n = 0
    for m in tee.data.materials:
        if m and m.use_nodes and not m.get('kw_fold'):
            if _bsdf_normal_chain(m, heights): m['kw_fold'] = 1; n += 1
    # slightly looser sleeves: sleeve verts (outside the shoulder joints) out along their normal
    rw = G.rest_world; sx = 0.5 * abs(rw['upper_arm.L'][0].x - rw['upper_arm.R'][0].x); cx = 0.5 * (rw['upper_arm.L'][0].x + rw['upper_arm.R'][0].x)
    co = HGH._mix_world(tee); nv = len(co); nr = np.empty(nv * 3); tee.data.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    w = np.clip((np.abs(co[:, 0] - cx) - (sx + 0.02)) / 0.04, 0, 1)
    if tee.data.shape_keys is None: tee.shape_key_add(name='Basis', from_mix=False)
    kb = tee.data.shape_keys.key_blocks; base = np.empty(nv * 3); kb[0].data.foreach_get('co', base)
    k = tee.shape_key_add(name='kw_loose', from_mix=False); k.data.foreach_set('co', (base.reshape(-1, 3) + nr * (sleeve_mm / 1000) * w[:, None]).ravel()); k.value = 1.0
    log('fold tee', tee.name, 'materials', n, 'jersey', img is not None, 'sleeve verts', int((w > 0).sum()), 'loosen mm', sleeve_mm)


def _mix_local(o):
    kb = o.data.shape_keys.key_blocks if o.data.shape_keys else None; n = len(o.data.vertices); co = np.empty(n * 3)
    if kb is None: o.data.vertices.foreach_get('co', co); return co.reshape(-1, 3)
    kb[0].data.foreach_get('co', co); out = co.reshape(-1, 3).copy(); a = np.empty(n * 3); b = np.empty(n * 3)
    for k in kb[1:]:
        if k.mute or abs(k.value) < 1e-4: continue
        k.data.foreach_get('co', a); k.relative_key.data.foreach_get('co', b); out += k.value * (a - b).reshape(-1, 3)
    return out


def stock_top(G, teal=(0.62, 1.0, 0.84)):
    lib = os.path.join(HGH.LIB, 'm_old_caucasian.blend')
    with bpy.data.libraries.load(lib, link=False) as (src, dst):
        names = list(src.objects); log('stock lib objects', [n for n in names if n.startswith('HG_')][:40])
        top = next((n for n in names if 'SHIRT' in n.upper() or 'TOP' in n.upper() or 'HOODIE' in n.upper() or 'POLO' in n.upper()), None)
        body = next((n for n in names if n.startswith('HG_Body')), None)
        dst.objects = [n for n in (top, body) if n]
    objs = {o.name: o for o in dst.objects if o is not None}
    T = next((o for o in objs.values() if not o.name.startswith('HG_Body')), None); HB = next((o for o in objs.values() if o.name.startswith('HG_Body')), None)
    if T is None or HB is None: log('stock top: not found', top, body); return None
    bc = HB.users_collection[0] if HB.users_collection else None
    tee = next((o for o in G.meshes if 'SHIRT' in o.name.upper()), None)
    hb = _mix_local(HB); bb = _mix_local(G.body); tc = _mix_local(T)
    log('stock top', T.name, 'verts', len(tc), 'howard body verts', len(hb), 'ben body verts', len(bb), 'mods', [m.type for m in T.modifiers],
        'keys', [k.name for k in T.data.shape_keys.key_blocks][:12] if T.data.shape_keys else [])
    if len(hb) != len(bb): log('stock top: body topology differs, abort'); return None
    kd = KDTree(len(hb)); [kd.insert(hb[i], i) for i in range(len(hb))]; kd.balance()
    new = np.array([tc[i] + (bb[j] - hb[j]) for i in range(len(tc)) for j in [kd.find(tc[i])[1]]])
    T.shape_key_clear(); T.data.vertices.foreach_set('co', new.ravel()); T.data.update()
    sc = bpy.context.scene.collection
    if T.name not in sc.objects: sc.objects.link(T)
    T.parent = G.body.parent; T.matrix_parent_inverse = G.body.matrix_parent_inverse.copy(); T.matrix_world = G.body.matrix_world.copy()
    for m in T.modifiers:
        if m.type == 'ARMATURE': m.object = G.rig
    for m in T.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'GROUP':
                    for i_ in n.inputs:
                        if i_.type == 'RGBA' and 'color' in i_.name.lower() and not i_.is_linked: i_.default_value = (*teal, 1.0); log('stock top colour', n.name, i_.name)
    # Ben's body: hide under the new top with the same mask groups the Howard body uses
    hm = [m.vertex_group for m in HB.modifiers if m.type == 'MASK' and m.vertex_group]
    for g in hm:
        if g in G.body.vertex_groups and not any(m.type == 'MASK' and m.vertex_group == g for m in G.body.modifiers):
            mm = G.body.modifiers.new('kw_' + g, 'MASK'); mm.vertex_group = g; mm.invert_vertex_group = True
    if tee is not None: tee.hide_render = True; tee.hide_viewport = True
    bpy.data.objects.remove(HB)
    log('stock top fitted', T.name, 'masks from howard', hm, 'teal', teal)
    return T
