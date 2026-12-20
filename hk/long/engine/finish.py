# Finish one master: join shards, two-pass loudness to -14 LUFS, strip metadata, faststart.
# usage: finish.py TIMING.json MIX.wav SHARD_DIR FMT OUT.mp4
#        finish.py thumbs EP.py TIMING.json OUTDIR      (YouTube thumbnail 1280x720 + Facebook cover 1080x1920 from real frames)
#        finish.py chapters EP.py TIMING.json           (prints YouTube chapter list from the timing)
import sys, os, json, glob, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run(cmd, **kw): return subprocess.run(cmd, check=True, **kw)


def master(timing, mix, shard_dir, fmt, out):
    total = json.load(open(timing))['total']
    shards = sorted(glob.glob(os.path.join(shard_dir, f'{fmt}_*.mp4')))
    lst = os.path.join(shard_dir, f'list_{fmt}.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(s)}'\n" for s in shards))
    vid = os.path.join(shard_dir, f'video_{fmt}.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid])
    p = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rindex('{'):p.stderr.rindex('}') + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
          f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', mix, '-af', ln + ',aresample=48000', '-map', '0:v', '-map', '1:a',
         '-c:v', 'copy', '-bsf:v', 'filter_units=remove_types=6', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
         '-t', f'{total:.3f}', '-map_metadata', '-1', '-map_chapters', '-1', '-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact',
         '-metadata:s:v', 'handler_name= ', '-metadata:s:a', 'handler_name= ', '-metadata:s', 'language=und',
         '-movflags', '+faststart', out])
    print('wrote', out)


def chapters(ep_path, timing_path):
    import plan as PL
    ep = PL.load_episode(ep_path); P = PL.build(ep, json.load(open(timing_path)))
    out = []
    for ch, (en, zh) in enumerate(ep.CHAPTERS):
        t = 0 if ch == 0 else P['chap_t'][ch]
        m, s = divmod(int(t), 60)
        out.append((f'{m}:{s:02d}', en, zh))
    return out


def thumbs(ep_path, timing_path, outdir):
    import cairo, render as R, scenes as SC
    from draw import fillr, txt, fit, tw, INK, GOLD, WHITE, RED, col, ez
    os.makedirs(outdir, exist_ok=True)
    # YouTube thumbnail: the real split frame (1910 vs today) at line 1, bold text on top
    for fmt, size, name in (('h', (1280, 720), 'youtube_thumbnail_1280x720.jpg'), ('v', (1080, 1920), 'facebook_cover_1080x1920.jpg')):
        X = R.setup(ep_path, timing_path, fmt); L = X.L
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, L.W, L.H); c = cairo.Context(surf)
        l1 = X.lines[1]; t = max(l1['t0'] + 0.5, min(5.7, l1['t1'] - 0.2))
        c.save(); col(c, INK); c.paint(); SC.split_scene(c, L, dict(l1['v'], phase=1), 2.0, 5.0, t); c.restore()
        if fmt == 'h':
            # crop the art band, add bold headline
            out = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720); o = cairo.Context(out)
            o.scale(1280 / 1920, 1280 / 1920); o.set_source_surface(surf, 0, 0); o.paint()
            o = cairo.Context(out)
            fillr(o, 0, 560, 1280, 160, 0, INK, 0.92)
            txt(o, 'HK → GUANGZHOU', 40, 640, 'black', fit(o, 'HK → GUANGZHOU', 'black', 74, 760), WHITE)
            txt(o, '香港 → 廣州', 40, 696, 'zh', 44, GOLD)
            fillr(o, 800, 580, 450, 120, 26, GOLD); txt(o, '1 DAY', 1025, 634, 'black', 46, INK, 1, 'c')
            txt(o, 'HK$1,000', 1025, 684, 'black', 46, INK, 1, 'c')
            out.write_to_png(os.path.join(outdir, 'thumb.png'))
        else:
            fillr(c, 0, 1180, 1080, 740, 0, INK)
            txt(c, 'HK → GUANGZHOU', 540, 1300, 'black', fit(c, 'HK → GUANGZHOU', 'black', 92, 820), WHITE, 1, 'c')
            txt(c, '香港 → 廣州 · 門到門', 540, 1380, 'zh', 56, GOLD, 1, 'c')
            fillr(c, 290, 1440, 500, 110, 26, GOLD); txt(c, '1 DAY · HK$1,000', 540, 1512, 'black', fit(c, '1 DAY · HK$1,000', 'black', 52, 460), INK, 1, 'c')
            surf.write_to_png(os.path.join(outdir, 'thumb.png'))
        run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(outdir, 'thumb.png'), '-vf', f'scale={size[0]}:{size[1]}', '-q:v', '2',
             '-map_metadata', '-1', '-fflags', '+bitexact', os.path.join(outdir, name)])
        os.remove(os.path.join(outdir, 'thumb.png'))
        run(['exiftool', '-q', '-overwrite_original', '-all=', os.path.join(outdir, name)])
    print('thumbs ok')


if __name__ == '__main__':
    if sys.argv[1] == 'thumbs': thumbs(*sys.argv[2:5])
    elif sys.argv[1] == 'chapters':
        for t, en, zh in chapters(sys.argv[2], sys.argv[3]): print(t, en, '·', zh)
    else: master(*sys.argv[1:6])
