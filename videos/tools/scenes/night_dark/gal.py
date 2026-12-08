# «Чому вночі небо чорне» — procedural galaxies (sprites) and the deep-field fly-through.
#   sprite(kind, seed, n) -> HDR float32 (n, n, 3), centred, face-on (tilt/rotation applied at draw time)
#   Field: thousands of galaxies in a 3D box; draw(img, cam, ...) projects them, tiny ones as points, others as sprites.
import math
import numpy as np
import cv2

def _noise(n, seed, scale):
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((max(2, n // scale), max(2, n // scale))).astype(np.float32)
    return cv2.resize(g, (n, n), interpolation=cv2.INTER_CUBIC)

def fbm(n, seed, oct=5, base=4):
    v = np.zeros((n, n), np.float32); a = 1.0; tot = 0
    for o in range(oct):
        v += _noise(n, seed + o * 17, max(1, n // (base * 2 ** o))) * a; tot += a; a *= 0.55
    return v / tot

def sprite(kind, seed, n=256):
    rng = np.random.default_rng(seed)
    yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5 - n / 2) / (n / 2)
    r = np.hypot(xx, yy) + 1e-6; th = np.arctan2(yy, xx)
    img = np.zeros((n, n, 3), np.float32)
    warm = np.array([1.0, 0.80, 0.55], np.float32); blue = np.array([0.62, 0.76, 1.0], np.float32)
    pink = np.array([1.0, 0.45, 0.62], np.float32)
    if kind == 'spiral':
        m = int(rng.choice([2, 2, 2, 3, 4])); pitch = math.radians(rng.uniform(11, 22)); phase = rng.uniform(0, 6.3)
        rd = rng.uniform(0.18, 0.26)
        disk = np.exp(-r / rd)
        # logarithmic arms: the phase along the spiral; arms brighten a band of it
        u = (th - np.log(r / 0.05) / math.tan(pitch) * 1.0 + phase) * m / (2 * math.pi)
        arm = (0.5 + 0.5 * np.cos(2 * math.pi * u)) ** 3.5
        turb = fbm(n, seed + 3, 5, 5)
        arm = np.clip(arm * (1 + 1.6 * turb) + 0.25 * turb, 0, 2.5)
        lane = (0.5 + 0.5 * np.cos(2 * math.pi * (u + 0.16))) ** 6          # dust on the inner edge of each arm
        dust = np.clip(1 - 0.75 * lane * np.clip((r - 0.08) / 0.1, 0, 1) * np.exp(-r / 0.5), 0.15, 1)
        armw = disk * (0.25 + 2.2 * arm) * np.clip(1 - r, 0, 1) ** 0.8
        bul = np.exp(-(r / rng.uniform(0.04, 0.07)) ** 0.9) * rng.uniform(1.4, 2.6)
        img += armw[..., None] * blue * dust[..., None] * 0.9 + bul[..., None] * warm
        img += (disk * 0.4)[..., None] * np.array([0.95, 0.85, 0.75], np.float32) * dust[..., None]
        # star-forming knots along the arms
        k = int(rng.integers(200, 420))
        for _ in range(k):
            rr = rng.uniform(0.12, 0.85); arm_i = rng.integers(0, m)
            t0 = math.log(rr / 0.05) / math.tan(pitch) - phase + 2 * math.pi * arm_i / m + rng.normal(0, 0.12)
            x, y = n / 2 + rr * math.cos(t0) * n / 2, n / 2 + rr * math.sin(t0) * n / 2
            s = rng.uniform(0.35, 0.9) * n / 256
            c = pink if rng.random() < 0.55 else np.array([0.75, 0.85, 1.0], np.float32)
            g = np.exp(-((xx * n / 2 + n / 2 - x) ** 2 + (yy * n / 2 + n / 2 - y) ** 2) / (2 * s * s))
            img += g[..., None] * c * rng.uniform(0.25, 0.8) * math.exp(-rr / 0.6)
    elif kind == 'elliptical':
        q = rng.uniform(0.55, 1.0)
        re = rng.uniform(0.25, 0.45)
        rr = np.hypot(xx, yy / q)
        v = (1 + (rr / (re * 0.25)) ** 2) ** -1.2 * 1.6 * np.exp(-rr / 0.45)
        img += v[..., None] * np.array([1.0, 0.82, 0.60], np.float32)
    else:   # irregular: clumpy blue
        v = np.clip(fbm(n, seed, 5, 3) * 1.1 + 0.75, 0, None) ** 2 * np.exp(-(r / 0.42) ** 2) * 0.8
        img += v[..., None] * blue * 1.2
        for _ in range(int(rng.integers(10, 30))):
            x, y = rng.normal(0, 0.25, 2)
            g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * 0.012 ** 2))
            img += g[..., None] * (pink if rng.random() < 0.4 else blue) * rng.uniform(0.4, 1.2)
    img *= np.clip(1.08 - r, 0, 1)[..., None] ** 1.5
    return img.astype(np.float32)

def orient(sp, rot, inc):
    """rotate (deg) and tilt (cos inc squashes) a sprite"""
    n = sp.shape[0]
    M = cv2.getRotationMatrix2D((n / 2, n / 2), rot, 1.0)
    out = cv2.warpAffine(sp, M, (n, n), flags=cv2.INTER_LINEAR)
    q = max(0.12, math.cos(inc))
    out = cv2.resize(out, (n, max(2, int(n * q))), interpolation=cv2.INTER_AREA)
    pad = (n - out.shape[0]) // 2
    full = np.zeros_like(sp); full[pad:pad + out.shape[0]] = out
    M = cv2.getRotationMatrix2D((n / 2, n / 2), rng_rot(rot), 1.0)
    return cv2.warpAffine(full, M, (n, n), flags=cv2.INTER_LINEAR)

def rng_rot(r): return (r * 2.3) % 360

class Field:
    def __init__(self, seed=7, N=5000, depth=900.0, nsprites=48):
        rng = np.random.default_rng(seed)
        kinds = ['spiral'] * 6 + ['elliptical'] * 3 + ['irregular'] * 2
        self.sprites = []
        for i in range(nsprites):
            k = kinds[i % len(kinds)]
            sp = sprite(k, 1000 + i, 192)
            self.sprites.append(orient(sp, rng.uniform(0, 360), math.radians(rng.uniform(0, 75))))
        self.P = np.stack([rng.uniform(-260, 260, N), rng.uniform(-460, 460, N), rng.uniform(4, depth, N)], 1)
        self.size = rng.lognormal(math.log(3.0), 0.45, N)          # galaxy diameter (world units)
        self.idx = rng.integers(0, nsprites, N)
        self.gain = rng.lognormal(0, 0.35, N)
        self.depth = depth

    def draw(self, img, z_cam, f, roll=0.0, x_cam=0.0, y_cam=0.0, gain=1.0, fade_near=8.0):
        H, W = img.shape[:2]
        P = self.P.copy(); P[:, 2] = (P[:, 2] - z_cam) % self.depth
        P[:, 0] -= x_cam; P[:, 1] -= y_cam
        z = P[:, 2]
        ok = z > 0.5
        c, s = math.cos(roll), math.sin(roll)
        x = W / 2 + f * (P[:, 0] * c - P[:, 1] * s) / z
        y = H / 2 + f * (P[:, 0] * s + P[:, 1] * c) / z
        d = f * self.size / z                                       # screen diameter (px)
        # far fade (they come out of the dark), near fade (they slip past)
        a = np.clip((self.depth - z) / (self.depth * 0.45), 0, 1) ** 1.5 * np.clip((z - 0.6) / fade_near, 0, 1) * self.gain * gain
        ok &= (x > -d) & (x < W + d) & (y > -d) & (y < H + d) & (a > 0.005)
        order = np.argsort(-z)
        for i in order:
            if not ok[i]: continue
            di = d[i]
            if di < 2.2:
                xi, yi = int(x[i]), int(y[i])
                if 0 <= xi < W and 0 <= yi < H:
                    sp = self.sprites[self.idx[i]]
                    col = sp[sp.shape[0] // 2 - 3:sp.shape[0] // 2 + 3, sp.shape[1] // 2 - 3:sp.shape[1] // 2 + 3].mean((0, 1))
                    col = col / max(1e-6, col.max())
                    img[yi, xi] += col * a[i] * 0.55 * (di / 2.2) ** 1.0 + col * a[i] * 0.12
                continue
            n = max(3, int(di))
            sp = self.sprites[self.idx[i]]
            spr = cv2.resize(sp, (n, n), interpolation=cv2.INTER_AREA if n < sp.shape[0] else cv2.INTER_LINEAR)
            x0 = int(round(x[i] - n / 2)); y0 = int(round(y[i] - n / 2))
            xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + n), min(H, y0 + n)
            if xb <= xa or yb <= ya: continue
            # surface brightness: the same per pixel at any distance (a galaxy is extended)
            img[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0] * a[i] * 0.55
