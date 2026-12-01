"""Child look adapted from the kit's skin zoning and reflection treatment.

Work on stock MPFB materials in memory; no HG maps or scenes are used.
"""
import math
import os
import bpy
from mathutils import Vector
import heads_kw


def _falloff(v, c, r):
    q = max(0., 1. - abs(v - c) / r)
    return q*q*(3.-2*q)


def _attribute(obj, name, values):
    attr = obj.data.attributes.get(name) or obj.data.attributes.new(name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', values)


def _read(tree, key):
    n = tree.nodes.new('ShaderNodeAttribute')
    n.attribute_name = key
    return n.outputs['Fac']


def _math(tree, op, *args):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = op
    for socket, val in zip(node.inputs, args):
        if isinstance(val, (int, float)):
            socket.default_value = val
        else:
            tree.links.new(val, socket)
    return node.outputs[0]


def _mix(tree, factor, base, color):
    node = tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(factor, node.inputs[0])
    tree.links.new(base, node.inputs[1])
    node.inputs[2].default_value = (*color, 1)
    return node.outputs[0]


def skin(p):
    bpy.context.view_layer.update()
    b = p.body
    inv = b.matrix_world.inverted()
    e = inv @ p.bone_world('eye.L')
    chin = b.data.vertices[p.chin_index].co.z
    lid, brow, cheek, tzone = [], [], [], []
    for v in b.data.vertices:
        x, y, z = v.co
        x = abs(x)
        anterior = _falloff(y, e.y - .012, .074)
        zz = z - e.z
        ex = _falloff(x, abs(e.x), .024)
        lid.append(anterior * ex * _falloff(zz, -.008, .008))
        brow.append(anterior * _falloff(x, abs(e.x), .045) * _falloff(zz, .026, .035))
        cheek.append(anterior * _falloff(x, abs(e.x) + .015, .034) * _falloff(zz, -.033, .027))
        tzone.append(anterior * _falloff(x, 0, .027) * _falloff(z, chin + .11, .073))
    for label, values in [('child_lid', lid), ('child_brow', brow),
                          ('child_cheek', cheek), ('child_tzone', tzone)]:
        _attribute(b, label, values)
    for mat in {s.material for s in b.material_slots if s.material and s.material.node_tree}:
        t = mat.node_tree
        for g in list(t.nodes):
            if g.type != 'GROUP' or 'Pore strength' not in g.inputs:
                continue
            for name, value in {'Pore strength': .105, 'SSS strength': .36,
                                'SSS radius scale': .10, 'Contrast': .02,
                                'Clearcoat': .035}.items():
                if name in g.inputs and not g.inputs[name].is_linked:
                    g.inputs[name].default_value = value
            r = g.inputs.get('Roughness')
            if r is not None and not r.is_linked:
                rn = _math(t, 'MULTIPLY_ADD', _read(t, 'child_tzone'), -.045, .515)
                rn = _math(t, 'MULTIPLY_ADD', _read(t, 'child_lid'), -.105, rn)
                t.links.new(rn, r)
            tx = next((n for n in t.nodes if n.type == 'TEX_IMAGE' and n.image
                       and 'diffuse' in n.image.name.lower()), None)
            if tx is not None:
                dest = [l.to_socket for l in tx.outputs['Color'].links]
                # Soften painted brow and upper-bridge contrast; retain original
                # freckles and colour across the rest of the system diffuse.
                bw = _math(t, 'MULTIPLY', _read(t, 'child_brow'), .72)
                col = _mix(t, bw, tx.outputs['Color'], (.58, .36, .29))
                cw = _math(t, 'MULTIPLY', _read(t, 'child_cheek'), .13)
                col = _mix(t, cw, col, (.55, .235, .18))
                for d in dest:
                    t.links.new(col, d)


def eye(p):
    mat = p.assets['high-poly'].active_material
    for tree in [mat.node_tree] + [n.node_tree for n in mat.node_tree.nodes
                                  if n.type == 'GROUP' and n.node_tree]:
        for n in list(tree.nodes):
            for key, value in {
                'IrisMajorColor': (.135, .058, .018, 1.),
                'IrisMinorColor': (.044, .017, .006, 1.),
                'IrisSection4Color': (.021, .010, .006, 1.),
                'EyeWhiteColor': (.71, .64, .60, 1.),
                'OuterLayerRoughness': .105,
                'OuterLayerIOR': 1.24,
                'InnerLayerRoughness': .28,
                'IrisBumpStrength': .125,
                'Clearcoat': .035,
                'Clearcoat Roughness': .16,
            }.items():
                if key in n.inputs and not n.inputs[key].is_linked:
                    n.inputs[key].default_value = value
            if n.type not in ('BSDF_GLASS', 'BSDF_GLOSSY', 'BSDF_ANISOTROPIC'):
                continue
            if n.type == 'BSDF_GLASS' and n.outputs[0].is_linked:
                # As in kw-real, split refraction from reflection; don't dim
                # the transmission through the iris.
                tr = tree.nodes.new('ShaderNodeBsdfRefraction')
                gl = tree.nodes.new('ShaderNodeBsdfGlossy')
                fr = tree.nodes.new('ShaderNodeFresnel')
                mx = tree.nodes.new('ShaderNodeMixShader')
                gl.inputs['Color'].default_value = (.20, .20, .20, 1)
                for nm in ['Roughness', 'IOR', 'Normal']:
                    src = n.inputs.get(nm)
                    for dst in (node.inputs.get(nm) for node in [tr, gl, fr]):
                        if dst is not None and src is not None:
                            if src.is_linked:
                                tree.links.new(src.links[0].from_socket, dst)
                            elif nm != 'Normal':
                                dst.default_value = src.default_value
                targets = [l.to_socket for l in n.outputs[0].links]
                tree.links.new(fr.outputs[0], mx.inputs[0])
                tree.links.new(tr.outputs[0], mx.inputs[1])
                tree.links.new(gl.outputs[0], mx.inputs[2])
                for d in targets:
                    tree.links.new(mx.outputs[0], d)
            elif 'Color' in n.inputs and not n.inputs['Color'].is_linked:
                c = n.inputs['Color'].default_value
                n.inputs['Color'].default_value = tuple(float(v) * .22 for v in c[:3]) + (1.,)
        for n in tree.nodes:
            # The stock eye's outer material can also be Principled instead of glass.
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Specular IOR Level'].default_value = .14


def clothing(p):
    suit = p.assets['male_casualsuit04']
    # Use connected components of the original CC0 suit mesh: the large upper
    # island is the T-shirt, so the knees/pockets keep their source texture.
    m = suit.data
    neighbors = [[] for _ in m.vertices]
    for edge in m.edges:
        a, b = edge.vertices
        neighbors[a].append(b)
        neighbors[b].append(a)
    left = set(range(len(m.vertices)))
    islands = []
    while left:
        todo, island = [left.pop()], []
        while todo:
            i = todo.pop()
            island.append(i)
            for j in neighbors[i]:
                if j in left:
                    left.remove(j)
                    todo.append(j)
        islands.append(island)
    inv = suit.matrix_world.inverted()
    waist = (inv @ p.bone_world('spine04')).z
    weights = [0.] * len(m.vertices)
    for island in islands:
        avg = sum(m.vertices[i].co.z for i in island) / len(island)
        if avg > waist:
            for i in island:
                weights[i] = 1.
    if not any(weights) or all(weights):
        weights = [float(v.co.z > waist) for v in m.vertices]
    _attribute(suit, 'child_plain_tee', weights)
    for mat in {s.material for s in suit.material_slots if s.material and s.material.node_tree}:
        t = mat.node_tree
        for tx in [n for n in t.nodes if n.type == 'TEX_IMAGE'
                   and n.image and 'diffuse' in n.image.name.lower()]:
            links = [l.to_socket for l in tx.outputs['Color'].links]
            mx = _mix(t, _read(t, 'child_plain_tee'), tx.outputs['Color'], (.085, .194, .173))
            for l in links:
                t.links.new(mx, l)
    return {'islands': len(islands), 'tee_vertices': int(sum(weights))}


def _ghost(o):
    for k in ('visible_camera', 'visible_shadow', 'visible_diffuse',
              'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        setattr(o, k, False)


def hair(p):
    # Existing groom uses only child scalp geometry and procedural strand colour.
    prev = os.environ.get('KW_HAIR_DENSITY')
    os.environ['KW_HAIR_DENSITY'] = '.70'
    try:
        groom = heads_kw.strand_hair(p, 'short01', .32, 'child-upgrade')
    finally:
        if prev is None:
            os.environ.pop('KW_HAIR_DENSITY', None)
        else:
            os.environ['KW_HAIR_DENSITY'] = prev
    if groom is not None:
        _ghost(p.assets['short02'])
    brow = heads_kw.card_strands(p, [p.assets['eyebrow001']], 'brow', .55, 'child-upgrade')
    if brow is not None:
        _ghost(p.assets['eyebrow001'])
    lash = heads_kw.card_strands(p, [p.assets['eyelashes01']], 'lash', .35, 'child-upgrade')
    if lash is not None:
        _ghost(p.assets['eyelashes01'])
        for elem in lash.data.attributes['radius'].data:
            elem.value *= .48
    return {k: len(v.data.curves) if v is not None else 0
            for k, v in [('hair', groom), ('brows', brow), ('lashes', lash)]}


def apply(p):
    skin(p)
    eye(p)
    wardrobe = clothing(p)
    return {'groom': hair(p), 'wardrobe': wardrobe}
