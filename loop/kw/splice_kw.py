"""splice.py OLD.mp4 OLD.captions.json cues.json FRAMES_DIR OUT.mp4
Replace frames found in FRAMES_DIR (raw Blender f####.png) in OLD.mp4, finished with post_kw's grade/whip/caption, keep OLD audio."""
import sys, os, glob, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_kw as P
from PIL import Image
old, capj, cuej, fdir, out = sys.argv[1:6]
caps = json.load(open(capj))['caps']; cj = json.load(open(cuej)); fps = cj['fps']
cuts = P.whip_cuts(cj, fps)
idx = {int(os.path.basename(f)[1:5]): f for f in glob.glob(os.path.join(fdir, '**', 'f*.png'), recursive=True)}
W, H = P.W, P.H
n = int(round(cj['duration'] * fps))
if idx and max(idx) == n - 2: idx[n - 1] = idx[n - 2]     # post_kw repeats the last rendered frame
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', old, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', out + '.v.mp4'], stdin=subprocess.PIPE)
i = 0; rep = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    if i in idx:
        im = P.grade(Image.open(idx[i]).convert('RGB').resize((W, H), Image.LANCZOS))
        buf = P.caption(P.whip(im, i, cuts), i / fps, caps, cj.get('cap_y', 0.78), cj.get('cap_avoid')).tobytes(); rep += 1
    enc.stdin.write(buf); i += 1
enc.stdin.close(); assert enc.wait() == 0
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.v.mp4', '-i', old, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy',
                '-movflags', '+faststart', out], check=True)
os.remove(out + '.v.mp4'); print('frames', i, 'replaced', rep, 'of', len(idx))
