"""HK Unlocked 3D-miniature post pass (replaces the ink pass for this Reel): tilt-shift blur from our own Blender depth pass.
usage: python3 ink.py <pass_dir> <frame> <out.png>   (or: ink.py <pass_dir> <f0> <f1> <out_dir>)
Focus = median depth of the frame centre (auto-focus on the subject); blur grows with |log depth - log focus| and
with distance from the focus band, like a tilt-shift lens; then a touch of saturation/contrast for the toy look."""
import sys, os, numpy as np, cv2

W, H = 1080, 1920

def load(d, kind, f):
    return cv2.imread(os.path.join(d, f'{kind}_{f:04d}.png'), cv2.IMREAD_UNCHANGED)

def frame(d, f):
    img = load(d, 'img', f)[..., :3].astype(np.float32)
    dep = load(d, 'dep', f)
    dep = (dep[..., 0] if dep.ndim == 3 else dep).astype(np.float32) / 65535 * 300 + 1e-3
    c = dep[int(H * .38):int(H * .62), int(W * .3):int(W * .7)]
    fd = float(np.median(c))
    ld = np.abs(np.log(dep) - np.log(fd))
    yy = np.abs(np.linspace(-1, 1, H, dtype=np.float32))[:, None]
    band = np.clip((yy - 0.38) / 0.55, 0, 1)                       # extra blur toward top/bottom edges
    w = np.clip(ld * 1.6 + band * 0.55, 0, 1)
    w = cv2.GaussianBlur(w, (0, 0), 6)
    levels = [img] + [cv2.GaussianBlur(img, (0, 0), s) for s in (2.2, 5.0, 9.0)]
    x = w * 3
    L = np.stack(levels); i0 = np.clip(np.floor(x), 0, 2).astype(np.int32); a = np.clip(x - i0, 0, 1)[..., None]
    Y, X = np.mgrid[0:H, 0:W]
    out = L[i0, Y, X] * (1 - a) + L[i0 + 1, Y, X] * a
    hsv = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    out = (out - 128) * 1.05 + 131
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    d = sys.argv[1]
    if len(sys.argv) == 4:
        cv2.imwrite(sys.argv[3], frame(d, int(sys.argv[2])))
    else:
        f0, f1, od = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; os.makedirs(od, exist_ok=True)
        for f in range(f0, f1 + 1):
            if os.path.exists(os.path.join(d, f'img_{f:04d}.png')):
                cv2.imwrite(os.path.join(od, f'{f:04d}.png'), frame(d, f))
