"""HK Unlocked 3D-miniature grade for the Ocean Park plates (no ink lines: this Reel is the 3d_mini look).
usage: python3 ink.py <pass_dir> <f0> <f1> <out_dir>      reads <pass_dir>/img_####.png -> <out_dir>/####.png
Light grade only: a touch more saturation and contrast (toy-like), warm lift in the shadows, soft vignette.
Every frame gets the same grade (no flicker); output stays 1080x1920 PNG for the plate artifact."""
import sys, os, numpy as np, cv2

W, H = 1080, 1920
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = (1.0 - 0.16 * np.clip(_r - 0.55, 0, 1) ** 1.5)[..., None].astype(np.float32)


def grade(img):
    im = img[..., :3].astype(np.float32) / 255.0
    if im.shape[:2] != (H, W):
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 1)
    im = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    im = 0.5 + (im - 0.5) * 1.06                                    # gentle contrast
    im = im + (1 - im) * 0.0 + np.array([0.0, 0.006, 0.014]) * (1 - im)   # warm shadows (BGR)
    im = im * VIG
    return (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)


def main(a):
    d = a[0]
    if len(a) == 3:
        cv2.imwrite(a[2], grade(cv2.imread(os.path.join(d, 'img_%04d.png' % int(a[1])), cv2.IMREAD_UNCHANGED)))
        return
    f0, f1, out = int(a[1]), int(a[2]), a[3]
    os.makedirs(out, exist_ok=True)
    n = 0
    for f in range(f0, f1 + 1):
        p = os.path.join(d, 'img_%04d.png' % f)
        if not os.path.exists(p):
            print('missing', p); continue
        cv2.imwrite(os.path.join(out, '%04d.png' % f), grade(cv2.imread(p, cv2.IMREAD_UNCHANGED)), [cv2.IMWRITE_PNG_COMPRESSION, 3])
        n += 1
    print('ink', n, 'plates', f0, f1)


if __name__ == '__main__':
    main(sys.argv[1:])
