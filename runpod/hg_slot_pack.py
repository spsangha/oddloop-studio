# Pack every image of an HG episode slot into the .blend so render_kw (KW_HEADS=humgen) finds the maps.
# Maps above MAXPX (default 1024, the v1.2 packed look) are packed down-sized (the v1.2 look); the full-resolution originals of those maps are copied to
# TEXDIR (humgen/tex, used when KW_HG_TEX is set, cast v1.3+ style), matched by file name.
import bpy, os, sys, shutil
a = sys.argv[sys.argv.index('--') + 1:]; out, texdir = a[0], a[1]; MAXPX = int(a[2]) if len(a) > 2 else 1024
os.makedirs(texdir, exist_ok=True); n = miss = big = 0
SKIN = {nd.image.name for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('HG_Body') or 'teeth' in o.name.lower())
        for s_ in o.material_slots if s_.material and s_.material.node_tree for nd in s_.material.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image}
for im in bpy.data.images:
    if im.packed_file or im.source != 'FILE' or not im.filepath: continue
    f = bpy.path.abspath(im.filepath)
    if not os.path.isfile(f): miss += 1; print('PACK missing', im.name, f); continue
    im.filepath = f; im.reload()
    w, h = im.size
    if max(w, h) > MAXPX:
        dst = os.path.join(texdir, os.path.basename(f))
        if im.name in SKIN and not os.path.isfile(dst): shutil.copy2(f, dst)      # true-res skin/teeth maps only (heads_hg._true_res)
        s = MAXPX / max(w, h); im.scale(int(w * s), int(h * s)); big += 1
        im.pack()           # packs the scaled pixels (as PNG)
    else:
        im.pack()
    n += 1
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('PACK OK', out, 'packed', n, 'scaled', big, 'missing', miss)
