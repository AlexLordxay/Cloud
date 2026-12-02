# «Апофіс» — the «what if» impact as particles (after the dinosaurs film's three.js fx, scenes/chicxulub/shots.js:
# entry/impact), here in numpy + numba so it renders with the rest. Units: km, the Earth-fixed frame of render.py.
#   entry: a white-hot head with a glowing wake that cools to orange and red, then smoke
#   blast: the flash; a fireball of vapour flung up and out (drag), cooling into a smoke mushroom whose top spreads
#          into a cap; a curtain of ejecta on ballistic arcs; a dust skirt along the ground with the shock front
# Particles are «puffs»: a soft disc modulated by one of 16 noise sprites (billowy edges). Hot ones add light;
# smoke is drawn over, back to front, lit from above and warmed from below by the fireball.
import math
import numpy as np
import numba as nb

def _sprites(n=16, s=64, seed=3):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / (s - 1) * 2 - 1
    rr = np.sqrt(xx * xx + yy * yy)
    out = np.zeros((n, s, s), np.float32)
    for i in range(n):
        acc = np.zeros((s, s), np.float32); amp = 1.0; tot = 0.0
        for o, g in ((4, 1.0), (8, 0.5), (16, 0.25), (32, 0.12)):
            g_ = rng.random((o + 1, o + 1)).astype(np.float32)
            from PIL import Image
            up = np.asarray(Image.fromarray((g_ * 255).astype(np.uint8)).resize((s, s), Image.BICUBIC), np.float32) / 255
            acc += up * g; tot += g
        acc /= tot
        a = np.clip(1 - rr, 0, 1) ** 0.9 * np.clip((acc - 0.42) * 3.4 + 0.15 * (1 - rr), 0, 1)
        out[i] = a / max(a.max(), 1e-6)
    return out
SPR = _sprites()

@nb.njit(cache=True)
def k_splat(img, xs, ys, rs, cr, cg, cb, al, add, spr, sid, rot):
    """draws particles in the given order: add=1 → additive light (cr,cg,cb)*al*mask; add=0 → «over» with alpha al*mask"""
    H, W = img.shape[0], img.shape[1]
    S = spr.shape[1]
    for p in range(xs.shape[0]):
        r = rs[p]
        if r < 0.3: continue
        x0 = int(max(0, math.floor(xs[p] - r))); x1 = int(min(W, math.ceil(xs[p] + r + 1)))
        y0 = int(max(0, math.floor(ys[p] - r))); y1 = int(min(H, math.ceil(ys[p] + r + 1)))
        if x1 <= x0 or y1 <= y0: continue
        c, s = math.cos(rot[p]), math.sin(rot[p])
        for j in range(y0, y1):
            for i in range(x0, x1):
                dx = (i + 0.5 - xs[p]) / r; dy = (j + 0.5 - ys[p]) / r
                if dx * dx + dy * dy >= 1.0: continue
                if sid[p] < 0:
                    q = 1.0 - math.sqrt(dx * dx + dy * dy); m = q * q * q
                else:
                    u = (c * dx - s * dy) * 0.5 + 0.5; v = (s * dx + c * dy) * 0.5 + 0.5
                    m = spr[sid[p], min(S - 1, int(v * S)), min(S - 1, int(u * S))]
                if r < 2.5:
                    m = max(m, 1.0 - math.sqrt(dx * dx + dy * dy))
                a = al[p] * m
                if add[p] == 1:
                    img[j, i, 0] += cr[p] * a; img[j, i, 1] += cg[p] * a; img[j, i, 2] += cb[p] * a
                else:
                    a = min(a, 1.0)
                    img[j, i, 0] = img[j, i, 0] * (1 - a) + cr[p] * a
                    img[j, i, 1] = img[j, i, 1] * (1 - a) + cg[p] * a
                    img[j, i, 2] = img[j, i, 2] * (1 - a) + cb[p] * a

def heat_col(h):
    """h 1 → white-hot, 0.6 yellow, 0.35 orange, 0.15 deep red, 0 → none (linear HDR)"""
    h = np.clip(h, 0, 1)
    r = np.clip(h * 4.0, 0, 1) * (1.0 + 3.0 * h ** 2)
    g = np.clip((h - 0.15) * 2.2, 0, 1) * (0.55 + 3.0 * h ** 2)
    b = np.clip((h - 0.55) * 2.5, 0, 1) * (0.3 + 2.5 * h ** 2)
    return r, g, b

class Site:
    def __init__(self, I):
        self.I = np.asarray(I, float); self.up = self.I / np.linalg.norm(self.I)
        self.east = np.cross([0, 0, 1.0], self.up); self.east /= np.linalg.norm(self.east)
        self.north = np.cross(self.up, self.east)
    def at(self, e, n, u):
        return self.I + self.east * e + self.north * n + self.up * u

class Impact:
    """all particles generated once; positions are closed-form functions of the time since contact T (s, story time)"""
    def __init__(self, site, entry_dir, seed=1):
        S = self.S = site; rng = np.random.default_rng(seed)
        self.back = -np.asarray(entry_dir, float) / np.linalg.norm(entry_dir)     # from the site back up the path
        def rv(n): return rng.normal(size=(n, 3))
        # --- the wake (entry): born along the path at tau seconds before contact (path speed v km/s)
        self.V = 17.0
        n = 9000
        tau = rng.random(n) ** 0.8 * 7.0
        self.w_tau = tau; self.w_off = rv(n) * 0.06 * (1 + rng.random(n)[:, None] * 2)
        self.w_size = 0.15 + 0.6 * rng.random(n) ** 2; self.w_rot = rng.random(n) * 6.28; self.w_sid = rng.integers(0, 16, n)
        ns = 2600
        self.s_tau = rng.random(ns) * 7.0; self.s_off = rv(ns) * 0.25; self.s_size = 0.9 + 1.4 * rng.random(ns)
        self.s_rot = rng.random(ns) * 6.28; self.s_sid = rng.integers(0, 16, ns)
        # --- the fireball: vapour up and out (fastest straight up), drag 0.08/s, born in the first 0.5 s
        nf = 1600
        d = rv(nf); d /= np.linalg.norm(d, axis=1)[:, None]
        upc = d @ S.up; d[upc < 0] -= 2 * upc[upc < 0, None] * S.up[None]
        d += self.back[None] * 0.25; d /= np.linalg.norm(d, axis=1)[:, None]
        c = np.clip(d @ S.up, 0, 1)
        sp = 0.9 * (0.45 + 0.55 * c ** 1.3) * (0.35 + 0.65 * rng.random(nf) ** 0.5)
        self.f_v = d * sp[:, None]; self.f_b = rng.random(nf) * 0.5
        self.f_size = 1.2 + 2.4 * rng.random(nf) ** 1.5; self.f_rot = rng.random(nf) * 6.28; self.f_sid = rng.integers(0, 16, nf)
        # --- smoke: the column and the mushroom cap (born where the vapour got to, spreading sideways at the top)
        nk = 5500
        self.k_kind = rng.random(nk) < 0.45
        hz = rng.random(nk) * 6.28
        self.k_h = np.stack([np.cos(hz), np.sin(hz)], 1)
        self.k_b = 1.0 + rng.random(nk) * 6.0
        self.k_r0 = rng.random(nk) ** 0.6
        self.k_hgt = rng.random(nk)
        self.k_size = 0.7 + 1.6 * rng.random(nk); self.k_rot = rng.random(nk) * 6.28; self.k_sid = rng.integers(0, 16, nk)
        # --- the curtain: rock thrown at ~45° from the growing crater, ballistic, hot then dark
        nc = 6000
        ph = rng.random(nc) * 6.28; self.c_h = np.stack([np.cos(ph), np.sin(ph)], 1)
        self.c_b = 2.0 * rng.random(nc) ** 1.5; f = np.sqrt(self.c_b / 2.0)
        self.c_v = 1.1 * (1 - 0.7 * f) * (0.7 + 0.6 * rng.random(nc)); self.c_r0 = 0.25 * f
        self.c_size = 0.12 + 0.35 * rng.random(nc); self.c_rot = rng.random(nc) * 6.28; self.c_sid = rng.integers(0, 16, nc)
        # --- the ground skirt: dust rolling out with the shock front
        ng = 4200
        a = rng.random(ng) * 6.28; self.g_h = np.stack([np.cos(a), np.sin(a)], 1)
        self.g_lag = rng.random(ng) ** 1.2; self.g_hgt = rng.random(ng) ** 3 * 1.6
        self.g_size = 0.5 + 1.6 * rng.random(ng) ** 2; self.g_rot = rng.random(ng) * 6.28; self.g_sid = rng.integers(0, 16, ng)

    def head(self, T):
        """the head's position T seconds from contact (T < 0 before)"""
        return self.S.I + self.back * (-T) * self.V

    def ring_R(self, T):
        return 15.0 * min(1.0, (max(T, 0.0) / 8.0) ** 0.6)

    def draw(self, img, c, T, proj):
        """c: camera (km). proj(c, P) -> x, y, z arrays. Returns screen data for labels."""
        S = self.S; k = c[4]
        layers_add = []; layers_over = []
        def put(P, size_km, col, alpha, rot, sid, add):
            x, y, z = proj(c, P)
            ok = z > 0.05
            rp = np.where(ok, k * size_km / np.maximum(z, 1e-3), 0.0)
            (layers_add if add else layers_over).append((z, x, y, rp, col, alpha, rot, sid))
        if T < 0:
            # the wake: particles born at tau before contact live while (tau - (-T)) > 0, i.e. born already
            age = self.w_tau - (-T)
            al = (age > 0)
            hot = np.exp(-np.maximum(age, 0) / 0.6)
            alt_glow = np.clip((120.0 - self.w_tau * self.V) / 60.0, 0, 1)      # glows only once in the air (<120 km)
            P = S.I[None] + self.back[None] * (self.w_tau * self.V)[:, None] + self.w_off * (1 + np.maximum(age, 0)[:, None] * 0.8)
            r_, g_, b_ = heat_col(hot)
            a = al * alt_glow * (0.35 + 0.65 * hot) * 0.5
            put(P, self.w_size * (1 + np.maximum(age, 0) * 0.6), (r_, g_, b_), a, self.w_rot, self.w_sid, True)
            sa = self.s_tau - (-T)
            Ps = S.I[None] + self.back[None] * (self.s_tau * self.V)[:, None] + self.s_off * (1 + np.maximum(sa, 0)[:, None] * 0.5)
            aa = (sa > 0.6) * np.clip((sa - 0.6) / 1.2, 0, 1) * np.clip((120.0 - self.s_tau * self.V) / 60.0, 0, 1) * 0.22
            put(Ps, self.s_size * (1 + np.maximum(sa, 0) * 0.35), (np.full(len(sa), 0.22), np.full(len(sa), 0.20), np.full(len(sa), 0.19)), aa,
                self.s_rot, self.s_sid, False)
            # the head itself
            Hh = self.head(T); alt = -T * self.V
            g = float(np.clip((120.0 - alt) / 60.0, 0, 1))
            x, y, z = proj(c, Hh[None])
            if z[0] > 0:
                layers_add.append((z, x, y, np.array([k * (0.35 + 0.9 * g) / z[0]]), (np.array([5.0]), np.array([4.2]), np.array([3.4])),
                                   np.array([0.6 + 2.5 * g]), np.array([0.0]), np.array([-1])))
                layers_add.append((z, x, y, np.array([k * (2.5 + 7.0 * g) / z[0]]), (np.array([1.0]), np.array([0.55]), np.array([0.25])),
                                   np.array([0.25 * g]), np.array([1.0]), np.array([-1])))
        else:
            DR = 0.08
            # fireball vapour
            t_ = np.maximum(T - self.f_b, 0)
            dist = (1 - np.exp(-DR * t_)) / DR
            P = S.I[None] + S.up[None] * 0.2 + self.f_v * dist[:, None]
            hot = np.exp(-t_ / (2.5 + 2.0 * np.arange(len(t_)) % 3))
            r_, g_, b_ = heat_col(np.clip(hot * 1.1, 0, 1))
            a = (T > self.f_b) * np.clip(hot * 1.4, 0, 1) * 0.010
            put(P, self.f_size * (1 + t_ * 0.35), (r_, g_, b_), a, self.f_rot, self.f_sid, True)
            # the fireball's body: glowing billows (cooling from yellow-white to orange, red, then sooty brown)
            hb = np.exp(-t_ / 9.0) * (0.15 + 1.25 * (self.f_rot / 6.28) ** 2.2)
            rb, gb, bb = heat_col(np.clip(hb, 0, 1))
            soot = np.clip(1 - hb * 2.5, 0, 1)
            rb, gb, bb = heat_col(np.clip(hb * 0.75, 0, 0.8))
            col = (rb * 0.22 + soot * 0.22, gb * 0.18 + soot * 0.17, bb * 0.12 + soot * 0.13)
            put(P, self.f_size * (1 + t_ * 0.12), col, (T > self.f_b) * 0.55 * np.exp(-t_ / 12.0), self.f_rot + 1.0, (self.f_sid + 5) % 16, False)
            # smoke: column + cap
            sa = T - self.k_b
            live = sa > 0
            top = 32.0 * (1 - math.exp(-0.06 * T))                      # the top of the cloud (km)
            hgt = np.where(self.k_kind, top * (0.82 + 0.18 * self.k_hgt), top * self.k_hgt * 0.85)
            spread = np.where(self.k_kind, (2.0 + 0.9 * T) * self.k_r0, (0.8 + 0.18 * top * (1 - self.k_hgt * 0.5)) * self.k_r0)
            P = (S.I[None] + S.up[None] * hgt[:, None] + (S.east[None] * self.k_h[:, :1] + S.north[None] * self.k_h[:, 1:]) * spread[:, None]
                 + self.back[None] * 0.12 * hgt[:, None])
            var = 0.35 + 1.1 * (self.k_rot / 6.28) ** 1.3
            lit = np.clip(0.55 + 0.45 * self.k_hgt, 0, 1) * var * np.where(self.k_kind, 1.15, 0.95)
            warm = np.exp(-T / 7.0) * np.clip(1 - hgt / max(top, 1.0), 0, 1) ** 2
            sunset = np.clip((hgt - 0.4 * top) / max(top, 1.0), 0, 1) * (0.5 + 0.5 * np.clip(self.k_h[:, 0], 0, 1))
            col = (0.26 * lit + 1.4 * warm + 0.30 * sunset, 0.21 * lit + 0.5 * warm + 0.16 * sunset, 0.18 * lit + 0.12 * warm + 0.06 * sunset)
            a = live * np.clip(sa / 1.5, 0, 1) * 0.42
            put(P, self.k_size * (1 + 0.12 * np.maximum(sa, 0)) * (1 + 0.04 * top), col, a, self.k_rot + 0.02 * T, self.k_sid, False)
            # the curtain
            ct = T - self.c_b; live = ct > 0; ct = np.maximum(ct, 0)
            hd = S.east[None] * self.c_h[:, :1] + S.north[None] * self.c_h[:, 1:]
            vv = self.c_v * 0.707
            hgt = vv * ct - 0.5 * 0.0098 * 40 * ct ** 2                  # gravity sped up (the story clock is faster)
            P = S.I[None] + hd * (self.c_r0 + vv * ct)[:, None] + S.up[None] * np.maximum(hgt, 0)[:, None]
            hot = np.exp(-ct / 1.2)
            r_, g_, b_ = heat_col(hot)
            put(P, self.c_size, (r_ * 0.5 + 0.30, g_ * 0.5 + 0.23, b_ * 0.5 + 0.16), live * (hgt > 0.02) * 0.30 * np.exp(-ct / 6.0), self.c_rot, self.c_sid, False)
            # the dust skirt at the shock front
            R = self.ring_R(T)
            rr = R * (1 - 0.25 * self.g_lag)
            P = S.I[None] + (S.east[None] * self.g_h[:, :1] + S.north[None] * self.g_h[:, 1:]) * rr[:, None] + S.up[None] * (self.g_hgt * (0.4 + 0.08 * R))[:, None]
            v_ = 0.6 + 0.6 * (self.g_rot / 6.28)
            fl_ = 0.8 * math.exp(-T / 2.0)
            col = (0.48 * v_ + 0.27 * fl_, 0.36 * v_ + 0.15 * fl_, 0.25 * v_ + 0.06 * fl_)
            put(P, self.g_size * (1 + 0.05 * R), col, (T > 0.2) * 0.05 * np.exp(-T / 30.0) * (0.4 + 0.6 * (self.g_sid % 3 > 0)), self.g_rot, self.g_sid, False)
            # the flash and the lingering glow
            Gp = S.I + S.up * (0.6 + 3.0 * (1 - math.exp(-T / 2.0)))
            fl = math.exp(-T / 0.35) + 0.08 * math.exp(-T / 4.0)
            x, y, z = proj(c, Gp[None])
            if z[0] > 0:
                layers_add.append((z, x, y, np.array([k * (3.0 + 20.0 * fl) / z[0]]), (np.array([1.0]), np.array([0.8]), np.array([0.55])),
                                   np.array([2.5 * fl]), np.array([0.0]), np.array([-1])))
        # draw: smoke/rock back to front, then the light on top
        if layers_over:
            z = np.concatenate([L[0] for L in layers_over]); order = np.argsort(-z)
            cat = lambda i: np.concatenate([np.broadcast_to(L[i], L[0].shape) for L in layers_over])
            col = [np.concatenate([np.broadcast_to(L[4][q], L[0].shape) for L in layers_over]) for q in range(3)]
            k_splat(img, cat(1)[order].astype(np.float64), cat(2)[order].astype(np.float64), cat(3)[order].astype(np.float64),
                    col[0][order].astype(np.float64), col[1][order].astype(np.float64), col[2][order].astype(np.float64),
                    cat(5)[order].astype(np.float64), np.zeros(len(order), np.int64), SPR, cat(7)[order].astype(np.int64), cat(6)[order].astype(np.float64))
        if layers_add:
            cat = lambda i: np.concatenate([np.broadcast_to(L[i], L[0].shape) for L in layers_add])
            col = [np.concatenate([np.broadcast_to(L[4][q], L[0].shape) for L in layers_add]) for q in range(3)]
            n = len(cat(0))
            k_splat(img, cat(1).astype(np.float64), cat(2).astype(np.float64), cat(3).astype(np.float64), col[0].astype(np.float64),
                    col[1].astype(np.float64), col[2].astype(np.float64), cat(5).astype(np.float64), np.ones(n, np.int64), SPR,
                    cat(7).astype(np.int64), cat(6).astype(np.float64))
