"""HK Unlocked comic-ink pass (31 Dec 2026): bold pen lines and flat printed colour from our own Blender passes.
usage: ink.py <pass_dir> <frame> <out.png>  |  ink.py <pass_dir> <f0> <f1> <out_dir>   (PCT env = render percentage)"""
import sys, os, numpy as np, cv2
K = int(os.environ.get('PCT', '100')); W, H = 1080 * K // 100, 1920 * K // 100; S = K / 100
INK = np.array([38, 24, 22], np.float32); rng = np.random.default_rng(11)
def sn(sc, seed):
    sc = max(2, int(sc * S)); r = np.random.default_rng(seed); g = r.standard_normal((H // sc + 3, W // sc + 3)).astype(np.float32)
    g = cv2.resize(g, (W + 3 * sc, H + 3 * sc), interpolation=cv2.INTER_CUBIC)[:H, :W]; return g / (g.std() + 1e-6)
GRAIN = (1 + .012 * sn(3, 1) + .014 * cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), .7))[..., None]
FLECK = np.clip((sn(4, 21) + .6 * sn(26, 22) - 2.75) * 1.6, 0, 1)          # sparse printed flecks
DRY = np.clip((sn(5, 31) + .8 * sn(40, 32) - 1.5) * 1.2, 0, 1)
def load(d, k, f): return cv2.imread(os.path.join(d, f'{k}_{f:04d}.png'), cv2.IMREAD_UNCHANGED)
def frame(d, f):
    img = load(d, 'img', f)[..., :3].astype(np.float32); idx = load(d, 'idx', f)[..., 0].astype(np.int32)
    dep = load(d, 'dep', f)[..., 0].astype(np.float32) / 65535 * 700 + 1e-3; nrm = load(d, 'nrm', f)[..., ::-1].astype(np.float32) / 65535 * 2 - 1; sky = dep >= 698
    e = np.zeros((H, W), bool); ld = np.log(dep); lum = img.mean(-1)
    for ax in (0, 1):
        r = lambda a: np.roll(a, -1, ax); no = (idx == 1) | (r(idx) == 1); same = idx == r(idx)
        e |= (~same & ~no) | ((np.abs(ld - r(ld)) > .045) & ~no & ~((idx == 2) & same)) | (((nrm * r(nrm)).sum(-1) < .80) & same & (idx > 2))
        e |= same & (idx > 2) & (dep < 420) & (np.abs(lum - r(lum)) > 26)                 # colour breaks inside one object: windows, slabs, bracing
    e[-1] = False; e[:, -1] = False; ef = e.astype(np.float32)
    k = max(1, round(2 * S)); near = (dep < 14).astype(np.float32); line = cv2.dilate(ef, np.ones((k, k), np.uint8)) if S > .7 else ef
    line = np.maximum(line, cv2.dilate(ef * near, np.ones((k + 1, k + 1), np.uint8))); line = cv2.GaussianBlur(line, (0, 0), .6)
    sd = 1000 + f // 3; gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    line = cv2.remap(line, gx + sn(30, sd) * 1.3 * S, gy + sn(30, sd + 7) * 1.3 * S, cv2.INTER_LINEAR)
    dens = cv2.GaussianBlur(ef, (0, 0), 6 * S + 1); la = np.clip(line * 1.35, 0, 1) * (.86 + .14 * np.clip(sn(9, sd + 3), -1, 1)) * (1 - .45 * np.clip((dep - 60) / 260, 0, 1)) * (1 - .45 * np.clip((dens - .28) / .3, 0, 1)); la[sky] = np.minimum(la[sky], .5)
    col = cv2.GaussianBlur(img, (0, 0), .6 * S + .1); l = col.mean(-1, keepdims=True); col = l + (col - l) * 1.22; col = (col - 128) * 1.05 + 130
    fog = np.clip((dep - 150) / 480, 0, 1)[..., None] * (~sky)[..., None]; col = col * (1 - .30 * fog) + np.array([214, 226, 236], np.float32) * .30 * fog
    fl = (FLECK * (~sky) * .55 + DRY * (~sky) * (l[..., 0] < 120) * .16)[..., None]; col = col * (1 - fl) + INK * fl; col = col * GRAIN
    out = col * (1 - .95 * la[..., None]) + INK * .95 * la[..., None]; return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    d = sys.argv[1]
    if len(sys.argv) == 4: cv2.imwrite(sys.argv[3], frame(d, int(sys.argv[2])))
    else:
        f0, f1, od = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; os.makedirs(od, exist_ok=True)
        for f in range(f0, f1 + 1):
            if os.path.exists(os.path.join(d, f'img_{f:04d}.png')): cv2.imwrite(os.path.join(od, f'{f:04d}.png'), frame(d, f))
