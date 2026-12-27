# Поміняти фото в уже порахованій сцені: b3d.py <сцена> t0 t1 8 72 roi  →  python3 swap.py <сцена> <папка старих exr>  → work/birthvideo/exr/<сцена>
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import math, numpy as np, OpenEXR, rig as G
n, old = sys.argv[1:3]; W = 'work/birthvideo/exr'; os.makedirs(f'{W}/{n}', exist_ok=True); p_ = math.radians(G.PITCH); f, u = np.array([0, math.cos(p_), math.sin(p_)]), np.array([0, -math.sin(p_), math.cos(p_)])
def ld(p): c = OpenEXR.File(p, separate_channels=True).channels(); return np.stack([np.nan_to_num(np.asarray(c[k].pixels, np.float32)) for k in 'RGBA'], -1)
k_ = 0
for x in sorted(os.listdir(old)):
    o, q = f'{W}/{n}/{x}', f'{W}/{n}_roi/{x}'
    if os.path.exists(o) or not x.endswith('.exr'): continue
    a = ld(f'{old}/{x}')
    if os.path.exists(q):
        b = ld(q); h, w = a.shape[:2]; P, _ = G.orb(int(x[2:7]) / 30); P = np.asarray(P, float); k = h / 2 / math.tan(math.radians(G.FOV) / 2); z = P @ f; X, Y, R = w / 2 + k * P[0] / z, h / 2 - k * (P @ u) / z, k / z; yy, xx = np.mgrid[:h, :w]; m = (1 - np.clip((np.hypot(xx + .5 - X, yy + .5 - Y) / R - (.54 if G.CFG['photo'] else .84)) / .12, 0, 1))[..., None].astype(np.float32); a = a * (1 - m) + b * m
    elif '-any' not in sys.argv: continue
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {c: np.ascontiguousarray(a[..., i].astype(np.float16)) for i, c in enumerate('RGBA')}).write(o + '.tmp'); os.replace(o + '.tmp', o); k_ += 1
print('swap', n, k_)
