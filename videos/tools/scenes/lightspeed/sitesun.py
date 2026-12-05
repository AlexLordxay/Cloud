# The Sun exactly as the site draws it (planetarium/js/effects.js, createSunFx), ported to numba for the video:
#   surface  slow domain-warped convection (fbm), granulation (moving Worley cells with dark lanes, only where big enough
#            to see), the site's sun texture as «activity», sunspots (umbra, ragged penumbra, faculae), the site's colour
#            ramp, limb darkening and reddening
#   corona   a camera-facing glow hugging the limb: base glow, streamers, flickering flames (additive)
#   prominences  plasma arches standing on the surface (additive tubes with filaments)
# Noise: the site uses simplex noise; here value noise of the same scale (the look, not the exact pattern).
import math
import numpy as np
import numba as nb

@nb.njit(fastmath=True, inline='always')
def h3(i, j, k, s):
    v = math.sin(i * 127.1 + j * 311.7 + k * 191.3 + s * 74.7) * 43758.5453
    return v - math.floor(v)

@nb.njit(fastmath=True, inline='always')
def vn3(x, y, z, s):
    i = math.floor(x); j = math.floor(y); k = math.floor(z); fx = x - i; fy = y - j; fz = z - k
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    a = (h3(i, j, k, s) * (1 - fx) + h3(i + 1, j, k, s) * fx) * (1 - fy) + (h3(i, j + 1, k, s) * (1 - fx) + h3(i + 1, j + 1, k, s) * fx) * fy
    b = (h3(i, j, k + 1, s) * (1 - fx) + h3(i + 1, j, k + 1, s) * fx) * (1 - fy) + (h3(i, j + 1, k + 1, s) * (1 - fx) + h3(i + 1, j + 1, k + 1, s) * fx) * fy
    return a * (1 - fz) + b * fz

@nb.njit(fastmath=True, inline='always')
def sn(x, y, z, s):
    """signed noise in about -1..1 (stands in for the site's snoise)"""
    return vn3(x, y, z, s) * 2.0 - 1.0

@nb.njit(fastmath=True)
def fbm(x, y, z, o, s):
    """signed fbm, about -1..1 (as the site's fbm)"""
    n = 0.0; a = 0.5; t = 0.0
    for i in range(o):
        n += a * sn(x, y, z, s + i * 7.0); t += a
        x = x * 2.03 + 1.3; y = y * 2.03 - 0.7; z = z * 2.03 + 0.2; a *= 0.5
    return n / t * 1.6

@nb.njit(fastmath=True)
def worley(x, y, z, t):
    nx = math.floor(x); ny = math.floor(y); nz = math.floor(z); fx = x - nx; fy = y - ny; fz = z - nz
    F1 = 8.0; F2 = 8.0
    for k in range(-1, 2):
        for j in range(-1, 2):
            for i in range(-1, 2):
                ox = h3(nx + i, ny + j, nz + k, 1.0); oy = h3(nx + i, ny + j, nz + k, 2.0); oz = h3(nx + i, ny + j, nz + k, 3.0)
                ox = 0.5 + 0.38 * math.sin(t + 6.2831 * ox); oy = 0.5 + 0.38 * math.sin(t + 6.2831 * oy); oz = 0.5 + 0.38 * math.sin(t + 6.2831 * oz)
                rx = i + ox - fx; ry = j + oy - fy; rz = k + oz - fz
                d = rx * rx + ry * ry + rz * rz
                if d < F1:
                    F2 = F1; F1 = d
                elif d < F2:
                    F2 = d
    return math.sqrt(F1), math.sqrt(F2)

@nb.njit(fastmath=True, inline='always')
def ramp(h):
    h = min(1.0, max(0.0, h))
    if h < 0.4:
        k = h / 0.4; return 0.35 + (0.92 - 0.35) * k, 0.05 + (0.3 - 0.05) * k, 0.0 + 0.02 * k
    if h < 0.75:
        k = (h - 0.4) / 0.35; return 0.92 + 0.08 * k, 0.3 + 0.38 * k, 0.02 + 0.18 * k
    k = (h - 0.75) / 0.25; return 1.0, 0.68 + 0.25 * k, 0.2 + 0.52 * k

@nb.njit(fastmath=True, inline='always')
def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

@nb.njit(parallel=True, fastmath=True)
def k_sun(out, ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, k, rot, tex, spots, t, gain, cor_gain, tint_r, tint_g, tint_b):
    """the Sun of radius 1 at the origin (body frame: rot maps body -> world); adds the surface and the corona"""
    Hh, Ww = out.shape[0], out.shape[1]
    th_, tw_ = tex.shape[0], tex.shape[1]
    D = math.sqrt(ox * ox + oy * oy + oz * oz)
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = fx + X * rx + Y * ux; dy = fy + X * ry + Y * uy; dz = fz + X * rz + Y * uz
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            b = ox * dx + oy * dy + oz * dz
            c = D * D - 1.0
            disc = b * b - c
            tca = -b
            imp = math.sqrt(max(0.0, D * D - b * b))                # impact parameter (in radii)
            fp = max(tca, 1e-6) / k                                   # a pixel at the Sun, in radii
            cr = 0.0; cg = 0.0; cb = 0.0
            # ---- the corona (outside the limb, in the plane facing the camera)
            if tca > 0 and imp > 0.9 and imp < 4.4:
                r_ = imp; x_ = max(r_ - 1.0, 0.0)
                # the direction round the limb: in the camera frame
                qx = ox + dx * tca; qy = oy + dy * tca; qz = oz + dz * tca
                a1 = qx * rx + qy * ry + qz * rz; a2 = qx * ux + qy * uy + qz * uz
                al = math.sqrt(a1 * a1 + a2 * a2) + 1e-9; d1 = a1 / al; d2 = a2 / al
                base = math.exp(-x_ * 2.4) * 0.24 + math.exp(-x_ * 10.0) * 0.3
                stv = fbm(d1 * 2.4, d2 * 2.4, t * 0.02, 4, 11.0) * 0.5 + 0.5
                streamers = max(0.0, stv) ** 2.6 * math.exp(-x_ * 1.1) * 0.8
                flv = sn(d1 * 9.0, d2 * 9.0, x_ * 4.0 - t * 0.45, 23.0) * 0.5 + 0.5
                flames = max(0.0, flv) ** 3.0 * math.exp(-x_ * 5.5) * 2.0
                I = (base + streamers + flames) * smoothstep(0.986, 1.002, r_) * (1.0 - smoothstep(4.4 * 0.7, 4.4 * 0.98, r_))
                I = min(1.0, I) * cor_gain * math.exp(-x_ * 0.8)
                m = min(1.0, max(0.0, 1.0 - x_ * 0.7))
                cr = (1.0 + 0.0 * m) * I; cg = (0.42 + 0.30 * m) * I; cb = (0.08 + 0.30 * m) * I
            # ---- the surface
            sr = 0.0; sg = 0.0; sb = 0.0; cov = 0.0
            if disc > 0 and tca > 0:
                cov = min(1.0, max(0.0, (1.0 - imp) / max(fp, 1e-9) + 0.5))
                tt = tca - math.sqrt(max(0.0, disc))
                hx = ox + dx * tt; hy = oy + dy * tt; hz = oz + dz * tt
                hn = math.sqrt(hx * hx + hy * hy + hz * hz); hx /= hn; hy /= hn; hz /= hn
                mu = max(0.0, -(hx * dx + hy * dy + hz * dz))
                # body frame (the site's sphere: y up)
                px = rot[0, 0] * hx + rot[1, 0] * hy + rot[2, 0] * hz
                py = rot[0, 1] * hx + rot[1, 1] * hy + rot[2, 1] * hz
                pz = rot[0, 2] * hx + rot[1, 2] * hy + rot[2, 2] * hz
                # big convection cells, domain-warped
                qx = px * 2.2 + fbm(px * 1.6 + t * 0.02, py * 1.6, pz * 1.6, 2, 1.0)
                qy = py * 2.2 + fbm(px * 1.6 + 7.3 - t * 0.02, py * 1.6, pz * 1.6, 2, 2.0)
                qz = pz * 2.2 + fbm(px * 1.6 + 13.1 + t * 0.015, py * 1.6, pz * 1.6, 2, 3.0)
                big = fbm(qx, qy, qz + t * 0.03, 4, 4.0) * 0.5 + 0.5
                # granulation where the cells are big enough to see
                wsh = sn(px * 22.0 + t * 0.05, py * 22.0, pz * 22.0, 5.0) * 0.35
                gx = px * 70.0 + wsh; gy = py * 70.0 + wsh; gz = pz * 70.0 + wsh
                fw = 70.0 * fp / max(mu, 0.1) * 2.0
                detail = 1.0 - smoothstep(0.35, 1.0, fw)
                gran = 0.62
                if detail > 0.0:
                    F1, F2 = worley(gx, gy, gz, t * 0.6)
                    lanes = smoothstep(0.0, 0.14, F2 - F1)
                    cell = 1.0 - F1 * 0.55
                    gr = lanes * cell * (0.9 + 0.2 * sn(gx * 0.4 + t * 0.1, gy * 0.4, gz * 0.4, 6.0))
                    gran = 0.62 * (1 - detail) + gr * detail
                # the site's texture as activity (equirectangular, y up)
                lon = math.atan2(pz, px); lat = math.asin(max(-1.0, min(1.0, py)))
                u = 0.5 - lon / (2 * math.pi); v = 0.5 - lat / math.pi
                tx = int((u % 1.0) * tw_) % tw_; ty = min(th_ - 1, max(0, int(v * th_)))
                act = tex[ty, tx, 0] * 0.3 + tex[ty, tx, 1] * 0.5 + tex[ty, tx, 2] * 0.2
                heat = 0.18 + big * 0.42 + gran * 0.28 + act * 0.3
                # sunspots
                for s_ in range(spots.shape[0]):
                    ang = math.acos(max(-1.0, min(1.0, px * spots[s_, 0] + py * spots[s_, 1] + pz * spots[s_, 2])))
                    w0 = spots[s_, 3]
                    if ang > w0 * 3.6: continue
                    w = w0 * (1.0 + 0.25 * sn(px * 40.0 + s_, py * 40.0, pz * 40.0, 8.0))
                    pen = 1.0 - smoothstep(w * 0.55, w, ang)
                    umb = 1.0 - smoothstep(w * 0.2, w * 0.45, ang)
                    fac = (1.0 - smoothstep(w, w * 2.8, ang)) * (1.0 - pen)
                    heat = heat * (1.0 - 0.42 * pen) * (1.0 - 0.55 * umb) + fac * 0.08
                r_, g_, b_ = ramp(heat)
                # limb darkening and reddening
                ld = 0.6 + 0.4 * mu ** 0.6
                r_ *= ld; g_ *= ld; b_ *= ld
                kk = mu ** 0.3
                r_ = r_ * kk + r_ * 1.0 * (1 - kk); g_ = g_ * kk + g_ * 0.72 * (1 - kk); b_ = b_ * kk + b_ * 0.5 * (1 - kk)
                sr = r_ * 1.08 * gain * tint_r; sg = g_ * 1.08 * gain * tint_g; sb = b_ * 1.08 * gain * tint_b
            out[j, i, 0] = out[j, i, 0] * (1 - cov) + sr * cov + cr * gain * tint_r
            out[j, i, 1] = out[j, i, 1] * (1 - cov) + sg * cov + cg * gain * tint_g
            out[j, i, 2] = out[j, i, 2] * (1 - cov) + sb * cov + cb * gain * tint_b

def spots(seed=3, n=6):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        lat = math.radians(rng.uniform(-35, 35)); lon = rng.uniform(0, 2 * math.pi)
        d = np.array([math.cos(lat) * math.cos(lon), math.sin(lat), math.cos(lat) * math.sin(lon)])
        if abs(d[1]) < 0.09: d[1] = 0.12 * (1 if d[1] >= 0 else -1)
        d /= np.linalg.norm(d)
        out.append([d[0], d[1], d[2], rng.uniform(0.025, 0.06)])
    return np.array(out, np.float64)

def prominences(seed=5, n=7):
    """the site's arches: two feet on the surface, a height, a tube radius; [(points (k,3) in the body frame, radius)]"""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        lat = math.radians(rng.uniform(-50, 50)); lon = rng.uniform(0, 2 * math.pi)
        A = np.array([math.cos(lat) * math.cos(lon), math.sin(lat), math.cos(lat) * math.sin(lon)])
        ref = np.array([1.0, 0, 0]) if abs(A[1]) > 0.9 else np.array([0, 1.0, 0])
        side = np.cross(A, ref); side /= np.linalg.norm(side)
        ang = rng.uniform(0, 2 * math.pi)
        side = side * math.cos(ang) + np.cross(A, side) * math.sin(ang)
        sep = rng.uniform(0.08, 0.28); hgt = rng.uniform(0.12, 0.5); twist = rng.uniform(-0.06, 0.06)
        c_, s_ = math.cos(sep), math.sin(sep)
        Bv = A * c_ + np.cross(side, A) * s_ + side * (side @ A) * (1 - c_)
        nrm_ = np.cross(A, Bv); nrm_ /= np.linalg.norm(nrm_)
        pts = []
        for k in range(25):
            s = k / 24
            d = A * (1 - s) + Bv * s; d /= np.linalg.norm(d)
            d = d + nrm_ * math.sin(math.pi * s) * twist; d /= np.linalg.norm(d)
            pts.append(d * (0.995 + hgt * math.sin(math.pi * s) * (1 + 0.15 * math.sin(3 * math.pi * s))))
        out.append((np.array(pts), rng.uniform(0.025, 0.05), rng.uniform(0, 100)))
    return out
