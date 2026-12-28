# швидкий перегляд EXR: look.py a.exr out.jpg gain
import sys, numpy as np, cv2, OpenEXR
def chans(p):
    return {k: np.asarray(v.pixels, np.float32) for q in OpenEXR.File(p, separate_channels=True).parts for k, v in q.channels.items() if 'Noisy' not in k}
def rgba(p):
    c = chans(p); s = [k for k in c if k.endswith('.R') or k == 'R']; s = ([k for k in s if 'Combined' in k] or s)[0][:-1]; return np.stack([c[s + q] for q in 'RGBA'], -1), next((v for k, v in c.items() if 'Mist' in k), None)
def layers(p):
    """RGBA, глибина (м), маска далекого 0…1 (гори й небо)"""
    c = chans(p); g = lambda n: next(v for k, v in c.items() if n in k); a = rgba(p)[0]; return a, g('Depth'), np.clip(g('farmask') + 1 - np.clip(a[..., 3], 0, 1), 0, 1)
if __name__ == '__main__':
    a, m = rgba(sys.argv[1]); print(a.shape, np.percentile(a[..., :3], (50, 99, 99.9)), None if m is None else (m.min(), m.max())); v = np.maximum(a[..., :3], 0) * float(sys.argv[3]) * np.clip(a[..., 3:], 0, 1); cv2.imwrite(sys.argv[2], (np.clip(v / (1 + v * .35), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1])
