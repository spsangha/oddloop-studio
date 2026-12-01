"""cloth-against-cloth numbers (local): every multi-garment ready outfit, 4 poses, A (today) vs L (method D + layer pass).
blender -b -P cf_layer.py -- out.csv Char[=Outfit,Outfit] ..."""
import sys, os, json, time, glob, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['KW_SNUG'] = '1'
import bpy
import numpy as np
import snugfit_kw as SF
import wardrobe_hg as WH
import ep_clothfit as EC

argv = sys.argv[sys.argv.index('--') + 1:]; out = argv[0]; want = argv[1:]
new = not os.path.isfile(out); fh = open(out, 'a', newline=''); wr = csv.writer(fh)
if new: wr.writerow(['char', 'outfit', 'garment', 'method', 'pose', 'cloth_in_cloth_mm', 'in_of', 'cloth_through_cloth_mm', 'through_of', 'layer_mm', 'body_in_vis_free_mm', 'body_out_vis_free_mm', 'order', 'seconds'])
INV = {v: k for k, v in EC.SLOT.items()}
for spec in want:
    char, _, ol = spec.partition('='); slot = EC.SLOT[char]
    outs = ol.split(',') if ol else sorted(os.path.basename(f)[len(slot) + 2:-5] for f in glob.glob(os.path.join(WH.READY, slot + '__*.json')))
    for outfit in outs:
        meta = json.load(open(os.path.join(WH.READY, f'{slot}__{outfit}.json')))
        if len(meta['garments']) < 2: continue
        t0 = time.time(); sc, rig, body, garments, meta, p = EC.build(char, outfit, 'stand'); W = p.hg.snug; order = W['order']
        print('CFL', char, outfit, 'order', [g.name for g in order], 'thick_in', [round(1000 * SF.thick_in(g), 1) for g in order], 'build s', round(time.time() - t0, 1), flush=True)
        for meth in os.environ.get('CF_METHODS', 'A,L').split(','):
            EC._state(body, garments, meth == 'L')
            for pose, f in [(k, v) for k, v in EC.FR.items() if not os.environ.get('CF_POSES') or k in os.environ['CF_POSES'].split(',')]:
                t1 = time.time(); sc.frame_set(f)
                if meth == 'L': W['last'] = None; WH.frame()
                else:
                    for g in garments:
                        kb = g.data.shape_keys.key_blocks if g.data.shape_keys else {}
                        if 'KW_Snug_held' in kb: kb['KW_Snug_held'].value = 0.0
                    SF.upd()
                vis = W['visible'] if meth == 'L' else SF.visible_mask(body)
                L = SF.measure_layers(order)
                for g in order:
                    c, fl = W['cov'][g.name]; r = SF.measure(body, g, c, fl, vis); l = L.get(g.name, {})
                    lm = max(l.get('in_mm', 0.0), l.get('through_mm', 0.0)) if l else ''
                    wr.writerow([char, outfit, g.name, meth, pose, l.get('in_mm', ''), l.get('in_of', ''), l.get('through_mm', ''), l.get('through_of', ''), lm,
                                 r.get('worst_vis_free_mm', 0.0), r.get('poke_vis_free_mm', 0.0), '>'.join(x.name for x in order), round(time.time() - t1, 1)])
                    if l: print('CFL', char, outfit, meth, pose, g.name, l, 'body', r.get('worst_vis_free_mm', 0.0), r.get('poke_vis_free_mm', 0.0), flush=True)
                fh.flush()
fh.close()
