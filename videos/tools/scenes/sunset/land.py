# «Найраніший захід» — the ground shots: a viewpoint on a low cape of a wide Dnipro reservoir in December.
# Everything is drawn in the observer's angular frame (az from north clockwise, el above the horizon), so a camera
# is only a direction + a field of view (yaw, pitch, fov) and the world never needs meshes:
#   sky      single-scattering atmosphere (Rayleigh + Mie + ozone, the Earth's shadow), on a coarse (az, el) grid per frame
#   clouds   two layers (altocumulus 4 km, cirrus 9 km) lit by the Sun through the air — pink undersides after sunset
#   sun      the disc through refraction (flattened at the horizon), coloured by the air it shines through
#   ground   the far horizon (a flat plain, hills away from the sunset point), the far bank, the water (reflects the sky,
#            the sun's glitter path, the town and its lights, with ripples), the near bank
#   town     a sprite in (az, el) at the far bank (build_town): panel blocks, houses, a church, a water tower, a mast,
#            bare trees, street lights — windows light up one by one as the Sun goes down
# Units: km, degrees outside the kernels, radians inside. Output: an HDR float32 image (H x W x 3).
import math, os
import numpy as np
import numba as nb

W, H = 1080, 1920
RE = 6371.0
H_OBS = 0.012                 # the observer: 12 m above the water
D_BANK = 1.6                  # the far bank, km
GAP_AZ, GAP_W = 233.25, 0.95  # where the water reaches the horizon (the sunset point on 12 Dec): a channel
RISE_AZ = 127.6               # the sunrise point on 31 Dec: the far skyline is flat there too
SUN_R = math.radians(0.2666)
SUN_RAD = 160.0              # the disc's radiance relative to the sky model (kept low enough to stay orange)
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(TOOLS, 'work', 'sunset')

# ------------------------------------------------------------------ small helpers
@nb.njit(inline='always')
def sat(x): return min(1.0, max(0.0, x))

@nb.njit(inline='always')
def smooth(a, b, x):
    t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t)

@nb.njit(inline='always')
def ihash(n):
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    n = (n * 2246822519) & 0xffffffff
    n = n ^ (n >> 15)
    return (n & 0xffffff) / 16777216.0

@nb.njit(inline='always')
def hsh(n):
    return ihash(np.int64(math.floor(n * 4096.0)) * 668265263 + 12345)

@nb.njit(inline='always')
def hsh2(x, y):
    return ihash(np.int64(math.floor(x)) * 374761393 + np.int64(math.floor(y)) * 668265263)

@nb.njit(inline='always')
def vn(x, y):
    ix = math.floor(x); iy = math.floor(y); fx = x - ix; fy = y - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = hsh2(ix, iy); b = hsh2(ix + 1, iy); c = hsh2(ix, iy + 1); d = hsh2(ix + 1, iy + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

@nb.njit(inline='always')
def fbm(x, y, o):
    s = 0.0; a = 0.5; n = 0.0
    for _ in range(o):
        s += vn(x, y) * a; n += a; x = x * 2.03 + 17.1; y = y * 2.01 + 3.7; a *= 0.5
    return s / n

@nb.njit(inline='always')
def tex(img, u, v):
    """bilinear, wrapping, 2-D float32 texture; u, v in texels"""
    h, w = img.shape
    x0 = math.floor(u); y0 = math.floor(v); fx = u - x0; fy = v - y0
    x0 = int(x0) % w; y0 = int(y0) % h; x1 = (x0 + 1) % w; y1 = (y0 + 1) % h
    return (img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) + (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy

# ------------------------------------------------------------------ the atmosphere
BR = (5.8e-3, 13.5e-3, 33.1e-3)       # Rayleigh, per km at sea level
HR = 8.0
BMS = 8e-3                             # Mie scattering (a hazy winter evening)
HM = 1.3
BO = (0.65e-3, 1.881e-3, 0.085e-3)     # ozone absorption, per km at the peak
ATM = 60.0
NLH, NLM = 96, 256

@nb.njit
def make_od_lut():
    """optical depth (Rayleigh, Mie, ozone column) from height h towards a direction with cos-zenith mu, to the top;
    infinite (1e9) if the ray hits the ground"""
    out = np.zeros((NLH, NLM, 3), np.float64)
    for i in range(NLH):
        h = ATM * (i / (NLH - 1)) ** 2
        r0 = RE + h
        for j in range(NLM):
            mu = -1.0 + 2.0 * j / (NLM - 1)
            # ground?
            b = r0 * mu; c = r0 * r0 - RE * RE
            if mu < 0 and b * b - c > 0 and h > 0.0005:
                out[i, j, 0] = 1e9; out[i, j, 1] = 1e9; out[i, j, 2] = 1e9; continue
            ct = (RE + ATM) ** 2
            L = -b + math.sqrt(max(0.0, b * b - (r0 * r0 - ct)))
            n = 48; ds = L / n
            sr = 0.0; sm_ = 0.0; so = 0.0
            for k in range(n):
                s = (k + 0.5) * ds
                rr = math.sqrt(r0 * r0 + s * s + 2 * r0 * s * mu)
                hh = rr - RE
                if hh < 0: hh = 0.0
                sr += math.exp(-hh / HR) * ds; sm_ += math.exp(-hh / HM) * ds
                so += max(0.0, 1.0 - abs(hh - 25.0) / 15.0) * ds
            out[i, j, 0] = sr; out[i, j, 1] = sm_; out[i, j, 2] = so
    return out

@nb.njit(inline='always')
def od(T, h, mu, c):
    x = math.sqrt(sat(h / ATM)) * (NLH - 1); y = (min(1.0, max(-1.0, mu)) + 1.0) * 0.5 * (NLM - 1)
    i = min(NLH - 2, int(x)); j = min(NLM - 2, int(y)); fx = x - i; fy = y - j
    a = T[i, j, c]; b = T[i + 1, j, c]; cc = T[i, j + 1, c]; d = T[i + 1, j + 1, c]
    if a > 1e8 or b > 1e8 or cc > 1e8 or d > 1e8:
        s = 0.0; nn = 0
        for v in (a, b, cc, d):
            if v < 1e8:
                s += v; nn += 1
        if nn == 0: return 1e9
        return s / nn
    return (a * (1 - fx) + b * fx) * (1 - fy) + (cc * (1 - fx) + d * fx) * fy

@nb.njit(inline='always')
def trans_to_sun(T, px, py, pz, sx, sy, sz, c, mk):
    """transmittance from an Earth-centred point towards the Sun (soft Earth shadow), channel c"""
    r = math.sqrt(px * px + py * py + pz * pz)
    h = r - RE
    mu = (px * sx + py * sy + pz * sz) / r
    # tangent height of the sun ray (if it passes the limb): soft shadow over ~1 km
    b = px * sx + py * sy + pz * sz
    sh = 1.0
    if b < 0:
        ht = math.sqrt(max(0.0, r * r - b * b)) - RE
        sh = smooth(-0.3, 1.2, ht)
        if sh <= 0: return 0.0
        mu = max(mu, -math.sqrt(max(0.0, 1.0 - ((RE + 0.4) / r) ** 2)))   # stay on the lit side of the limb
    if c == 0: br = BR[0]; bo = BO[0]
    elif c == 1: br = BR[1]; bo = BO[1]
    else: br = BR[2]; bo = BO[2]
    tau = br * od(T, h, mu, 0) + BMS * mk * 1.11 * od(T, h, mu, 1) + bo * od(T, h, mu, 2)
    return math.exp(-tau) * sh

@nb.njit(parallel=True, fastmath=True)
def k_sky(out, trv, az0, az1, el0, el1, sx, sy, sz, T, h0, gm, mk):
    """out[ny, nx, 3]: sky radiance on the (az, el) grid; trv[ny, nx, 3]: transmittance from the observer along it
    (to the top of the air; for the Sun's disc and the clouds). sun = (sx, sy, sz) local (east, north, up)."""
    ny, nx = out.shape[0], out.shape[1]
    for j in nb.prange(ny):
        el = el0 + (el1 - el0) * j / (ny - 1)
        ce = math.cos(el); se = math.sin(el)
        for i in range(nx):
            az = az0 + (az1 - az0) * i / (nx - 1)
            dx = math.sin(az) * ce; dy = math.cos(az) * ce; dz = se
            mu = dx * sx + dy * sy + dz * sz
            pr = 3.0 / (16 * math.pi) * (1 + mu * mu)
            g = gm
            pm = 3.0 / (8 * math.pi) * (1 - g * g) * (1 + mu * mu) / ((2 + g * g) * (1 + g * g - 2 * g * mu) ** 1.5)
            r0 = RE + h0
            # path length to the top (or the ground)
            b = r0 * dz; c = r0 * r0 - (RE + ATM) ** 2
            L = -b + math.sqrt(b * b - c)
            cg = r0 * r0 - RE * RE
            if dz < 0 and b * b - cg > 0:
                L = min(L, -b - math.sqrt(b * b - cg))
            n = 40
            aR0 = 0.0; aR1 = 0.0; aR2 = 0.0; aM0 = 0.0; aM1 = 0.0; aM2 = 0.0
            tR = 0.0; tM = 0.0; tO = 0.0
            sprev = 0.0
            for k in range(n):
                # denser samples near the observer
                u1 = (k + 1.0) / n
                s1 = L * u1 * u1
                ds = s1 - sprev; s = sprev + ds * 0.5; sprev = s1
                px = dx * s; py = dy * s; pz = r0 + dz * s
                rr = math.sqrt(px * px + py * py + pz * pz)
                hh = max(0.0, rr - RE)
                dR = math.exp(-hh / HR) * ds; dM = math.exp(-hh / HM) * ds; dO = max(0.0, 1.0 - abs(hh - 25.0) / 15.0) * ds
                tR += dR * 0.5; tM += dM * 0.5; tO += dO * 0.5
                tm = BMS * mk * 1.11 * tM
                t0 = math.exp(-(BR[0] * tR + tm + BO[0] * tO)) * trans_to_sun(T, px, py, pz, sx, sy, sz, 0, mk)
                t1 = math.exp(-(BR[1] * tR + tm + BO[1] * tO)) * trans_to_sun(T, px, py, pz, sx, sy, sz, 1, mk)
                t2 = math.exp(-(BR[2] * tR + tm + BO[2] * tO)) * trans_to_sun(T, px, py, pz, sx, sy, sz, 2, mk)
                aR0 += t0 * dR * BR[0]; aR1 += t1 * dR * BR[1]; aR2 += t2 * dR * BR[2]
                aM0 += t0 * dM * BMS * mk; aM1 += t1 * dM * BMS * mk; aM2 += t2 * dM * BMS * mk
                tR += dR * 0.5; tM += dM * 0.5; tO += dO * 0.5
            ms = 0.10 / (4 * math.pi)
            # a little multiple scattering: a fraction of the single-scattered light, unphased (keeps the blue hour blue)
            out[j, i, 0] = aR0 * pr + aM0 * pm + ms * (aR0 + aM0)
            out[j, i, 1] = aR1 * pr + aM1 * pm + ms * (aR1 + aM1)
            out[j, i, 2] = aR2 * pr + aM2 * pm + ms * (aR2 + aM2)
            tm = BMS * mk * 1.11 * tM
            trv[j, i, 0] = math.exp(-(BR[0] * tR + tm + BO[0] * tO))
            trv[j, i, 1] = math.exp(-(BR[1] * tR + tm + BO[1] * tO))
            trv[j, i, 2] = math.exp(-(BR[2] * tR + tm + BO[2] * tO))

# ------------------------------------------------------------------ refraction (Saemundsson), degrees
@nb.njit(inline='always')
def refr(h_true_deg):
    h = max(-1.6, h_true_deg)
    return 1.02 / math.tan(math.radians(h + 10.3 / (h + 5.11))) / 60.0

@nb.njit(inline='always')
def true_from_app(h_app_deg):
    # invert once (good to ~0.01°)
    h = h_app_deg - refr(h_app_deg - 0.5)
    return h_app_deg - refr(h)

# ------------------------------------------------------------------ the far horizon: a plain, hills away from the sunset
@nb.njit(inline='always')
def hills(azd):
    """elevation (deg) of the far skyline at azimuth azd (deg), and its distance (km)"""
    flat = smooth(GAP_AZ - 9.0, GAP_AZ - 14.0, azd) + smooth(GAP_AZ + 9.0, GAP_AZ + 13.0, azd)
    flat = min(flat, smooth(RISE_AZ - 6.0, RISE_AZ - 10.0, azd) + smooth(RISE_AZ + 6.0, RISE_AZ + 10.0, azd))
    flat = min(1.0, flat)
    # the forest edge of the plain: a few hundredths of a degree
    e = 0.018 + 0.03 * fbm(azd * 3.1, 0.5, 3) + 0.006 * (vn(azd * 60.0, 2.0) - 0.5)
    # rolling hills (left: Kaniv-like heights; right: low ridges)
    hl = 0.20 + 0.55 * fbm(azd * 0.11 + 4.0, 1.3, 4) ** 1.3 + 0.08 * fbm(azd * 0.9, 7.1, 3)
    hl += 0.015 * (vn(azd * 70.0, 9.0) - 0.5) + 0.01 * (vn(azd * 190.0, 3.0) - 0.5)      # tree crowns on the crest
    return e * (1 - flat) + hl * flat, 9.0 + 4.0 * fbm(azd * 0.2, 2.0, 2)

@nb.njit(inline='always')
def bank_dist(azd):
    """distance of the far bank (km); in the gap the water runs to the horizon"""
    g = smooth(GAP_W + 0.04, GAP_W - 0.04, abs(azd - GAP_AZ))
    return D_BANK * (1 - g) + 40.0 * g

@nb.njit(inline='always')
def near_dist(azd):
    """the edge of the cape we stand on (km from the eye)"""
    return 0.0050 + 0.0012 * fbm(azd * 0.08, 5.0, 3)

# ------------------------------------------------------------------ the frame kernel
@nb.njit(parallel=True, fastmath=True)
def k_frame(img, yaw, pitch, fovk, sky, trv, az0, az1, el0, el1,
            sun_az, sun_el, esun, amb_f, amb_up, hz_col,
            cl_a, cl_b, wind_t, cl_cov, cl_cir,
            town, tid, t_az0, t_el1, t_res, town_k, lights_on, t_sec,
            snow, ripple, Tod, sx, sy, sz, lamp_k, reeds, mk, skm):
    Hh, Ww = img.shape[0], img.shape[1]
    cy, sy_ = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch)
    fx, fy, fz = sy_ * cp, cy * cp, sp
    rx, ry, rz = cy, -sy_, 0.0
    ux = ry * fz - rz * fy; uy = rz * fx - rx * fz; uz = rx * fy - ry * fx
    th, tw = town.shape[0], town.shape[1]
    for py in nb.prange(Hh):
        for px in range(Ww):
            a = (px + 0.5 - Ww / 2) / fovk; b = (py + 0.5 - Hh / 2) / fovk
            dx = fx + rx * a - ux * b; dy = fy + ry * a - uy * b; dz = fz + rz * a - uz * b
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            az = math.atan2(dx, dy)
            if az < 0: az += 2 * math.pi
            el = math.asin(dz)
            azd = math.degrees(az); eld = math.degrees(el)
            pix = 1.0 / fovk                                        # radians per pixel
            pixd = math.degrees(pix)
            r, g, bb = sky_at(sky, az, el, az0, az1, el0, el1)
            skf = 1.0
            # ---------------- sky: sun disc, clouds
            r, g, bb = add_sun(r, g, bb, az, el, sun_az, sun_el, esun, trv, az0, az1, el0, el1, pixd)
            if eld > -0.5:
                r, g, bb = clouds(r, g, bb, az, el, cl_a, cl_b, wind_t, cl_cov, cl_cir, Tod, sx, sy, sz, esun,
                                  amb_up, trv, az0, az1, el0, el1, mk)
            # ---------------- the far skyline
            hz, hd = hills(azd)
            cov = sat((hz - eld) / pixd + 0.5)                     # how much of the pixel is land
            if cov > 0:
                lr, lg, lb = land_col(azd, eld, hz, hd, amb_f, hz_col, snow)
                # below the skyline: the plain / the far bank / the water / the near bank
                if eld < 0:
                    d = H_OBS / math.tan(-el)
                    dbank = bank_dist(azd)
                    dnear = near_dist(azd)
                    if d < dbank:
                        lr, lg, lb = water(az, el, d, sky, trv, az0, az1, el0, el1, sun_az, sun_el, esun, town, tid,
                                           t_az0, t_el1, t_res, town_k, lights_on, t_sec, amb_f, hz_col, ripple,
                                           cl_a, cl_b, wind_t, cl_cov, cl_cir, Tod, sx, sy, sz, amb_up, pixd, lamp_k, mk)
                    else:
                        lr, lg, lb = plain(azd, d, amb_f, hz_col, snow)
                r = r * (1 - cov) + lr * cov; g = g * (1 - cov) + lg * cov; bb = bb * (1 - cov) + lb * cov
                skf *= 1 - cov
            # ---------------- the town on the far bank
            if town_k > 0:
                u = (azd - t_az0) / t_res; v = (t_el1 - eld) / t_res
                if 0 <= u < tw - 1 and 0 <= v < th - 1:
                    cr, cg, cb, ca, er, eg, eb = town_px(town, tid, u, v, lights_on, t_sec, pix / math.radians(t_res))
                    if ca > 0:
                        # facades lit by the sky behind the camera; haze of 1.6 km
                        tr = math.exp(-D_BANK / 14.0)
                        cr = cr * amb_f[0] * 0.45 * tr + hz_col[0] * (1 - tr) * ca + er * lamp_k
                        cg = cg * amb_f[1] * 0.45 * tr + hz_col[1] * (1 - tr) * ca + eg * lamp_k
                        cb = cb * amb_f[2] * 0.45 * tr + hz_col[2] * (1 - tr) * ca + eb * lamp_k
                        ca *= town_k
                        r = r * (1 - ca) + cr * town_k; g = g * (1 - ca) + cg * town_k; bb = bb * (1 - ca) + cb * town_k
                        skf *= 1 - ca
            # ---------------- the cape in front of us
            if reeds > 0 and eld < 1.5:
                fc, fr, fg, fb = near_bank(azd, eld, pixd, amb_f, snow, t_sec)
                if fc > 0:
                    r = r * (1 - fc) + fr * fc; g = g * (1 - fc) + fg * fc; bb = bb * (1 - fc) + fb * fc
                    skf *= 1 - fc
            skm[py, px] = skf
            img[py, px, 0] = r; img[py, px, 1] = g; img[py, px, 2] = bb

@nb.njit(inline='always')
def sky_at(sky, az, el, az0, az1, el0, el1):
    ny, nx = sky.shape[0], sky.shape[1]
    # azimuth may wrap
    a = az
    if a < az0 - math.pi: a += 2 * math.pi
    if a > az1 + math.pi: a -= 2 * math.pi
    x = (a - az0) / (az1 - az0) * (nx - 1); y = (el - el0) / (el1 - el0) * (ny - 1)
    x = min(nx - 1.001, max(0.0, x)); y = min(ny - 1.001, max(0.0, y))
    i = int(x); j = int(y); fx = x - i; fy = y - j
    r = (sky[j, i, 0] * (1 - fx) + sky[j, i + 1, 0] * fx) * (1 - fy) + (sky[j + 1, i, 0] * (1 - fx) + sky[j + 1, i + 1, 0] * fx) * fy
    g = (sky[j, i, 1] * (1 - fx) + sky[j, i + 1, 1] * fx) * (1 - fy) + (sky[j + 1, i, 1] * (1 - fx) + sky[j + 1, i + 1, 1] * fx) * fy
    b = (sky[j, i, 2] * (1 - fx) + sky[j, i + 1, 2] * fx) * (1 - fy) + (sky[j + 1, i, 2] * (1 - fx) + sky[j + 1, i + 1, 2] * fx) * fy
    return r, g, b

@nb.njit(fastmath=True)
def add_sun(r, g, b, az, el, sun_az, sun_el, esun, trv, az0, az1, el0, el1, pixd):
    # the pixel's true elevation (undo the refraction), its angular distance to the Sun's centre
    elt = math.radians(true_from_app(math.degrees(el)))
    da = az - sun_az
    if da > math.pi: da -= 2 * math.pi
    if da < -math.pi: da += 2 * math.pi
    dd = math.sqrt((da * math.cos(sun_el)) ** 2 + (elt - sun_el) ** 2)
    rr = dd / SUN_R
    pr = math.radians(pixd) / SUN_R
    if rr > 1.0 + pr: return r, g, b
    cov = sat((1.0 + pr * 0.5 - rr) / pr)
    mu = math.sqrt(max(0.0, 1 - min(1.0, rr) ** 2))
    ld = 1 - 0.6 * (1 - mu)                               # limb darkening
    tr, tg, tb = sky_at(trv, az, max(el, el0), az0, az1, el0, el1)
    k = esun * SUN_RAD * ld * cov
    return r + tr * k, g + tg * k * 0.97, b + tb * k * 0.92

@nb.njit(fastmath=True)
def clouds(r, g, b, az, el, cl_a, cl_b, wind_t, cov_a, cov_b, T, sx, sy, sz, esun, amb, trv, az0, az1, el0, el1, mk):
    """two cloud layers over the sky colour (r, g, b)"""
    se = math.sin(max(el, 0.0015))
    r0 = RE + H_OBS
    for layer in range(2):
        if layer == 0:
            hc = 4.2; cv = cov_a; tx = cl_a; sc = 0.55; wx = wind_t * 0.020; wy = wind_t * 0.006
        else:
            hc = 9.0; cv = cov_b; tx = cl_b; sc = 0.10; wx = wind_t * 0.035; wy = wind_t * 0.004
        if cv <= 0: continue
        rc = RE + hc
        d = math.sqrt(r0 * r0 * se * se + rc * rc - r0 * r0) - r0 * se       # distance along the ray to the layer
        ce = math.cos(el)
        X = math.sin(az) * ce * d; Y = math.cos(az) * ce * d                  # km on the ground, roughly
        hgt = tex(tx, (X * sc + wx) * 64.0, (Y * sc + wy) * 64.0)
        dk = smooth(70.0, 12.0, d)                                           # the detail fades with distance (aliasing)
        if layer == 0:
            hgt += (fbm(X * 1.6 + wx * 9.0, Y * 1.6 + wy * 9.0, 3) - 0.5) * 0.32 * dk
        else:
            hgt += (fbm(X * 0.5 + wx * 3.0, Y * 2.6 + wy * 3.0, 3) - 0.5) * 0.25 * dk
        den = smooth(1.0 - cv, 1.0 - cv + 0.28, hgt)
        if den <= 0.002: continue
        # fade into the haze far away
        far = math.exp(-d / (260.0 if layer == 0 else 320.0))
        den *= far * smooth(-0.2, 0.6, math.degrees(el))
        if den <= 0.002: continue
        # sunlight at the cloud point
        Px = math.sin(az) * ce * d; Py = math.cos(az) * ce * d; Pz = r0 + math.sin(el) * d
        mu = math.sin(az) * ce * sx + math.cos(az) * ce * sy + math.sin(el) * sz
        ph = 0.55 + 1.6 * (1 - 0.6 * 0.6) / (1 + 0.36 - 1.2 * mu) ** 1.5 / 4.0    # forward scattering + a floor
        thin = 1.0 - 0.55 * den                                                    # thin edges glow more
        lr = trans_to_sun(T, Px, Py, Pz, sx, sy, sz, 0, mk)
        lg = trans_to_sun(T, Px, Py, Pz, sx, sy, sz, 1, mk)
        lb = trans_to_sun(T, Px, Py, Pz, sx, sy, sz, 2, mk)
        tvr, tvg, tvb = sky_at(trv, az, max(el, el0), az0, az1, el0, el1)          # the air between us and the cloud
        kk = esun * 0.11 * ph * thin
        cr = (lr * kk + amb[0] * 0.55) * (0.35 + 0.65 * tvr)
        cg = (lg * kk + amb[1] * 0.55) * (0.35 + 0.65 * tvg)
        cb = (lb * kk + amb[2] * 0.55) * (0.35 + 0.65 * tvb)
        if layer == 1:
            den *= 0.55
        r = r * (1 - den) + cr * den; g = g * (1 - den) + cg * den; b = b * (1 - den) + cb * den
    return r, g, b

@nb.njit(fastmath=True)
def land_col(azd, eld, hz, hd, amb, hz_col, snow):
    """the far skyline: hills or the forest edge of the plain, hazed by distance"""
    tr = math.exp(-hd / 9.0)
    # a little texture: forest on the hills, snow on the fields between them
    f = fbm(azd * 9.0, eld * 40.0, 3)
    s = snow * smooth(0.55, 0.75, fbm(azd * 3.0, eld * 9.0 + 3.0, 3))
    al = 0.05 + 0.04 * f + 0.45 * s
    return (al * amb[0] * tr + hz_col[0] * (1 - tr), al * amb[1] * tr + hz_col[1] * (1 - tr),
            al * amb[2] * tr + hz_col[2] * (1 - tr))

@nb.njit(fastmath=True)
def plain(azd, d, amb, hz_col, snow):
    """the far bank and the plain behind it: fields (snowy in patches), tree lines"""
    tr = math.exp(-d / 9.0)
    x = math.radians(azd) * d
    rows = fbm(x * 1.2, d * 2.4, 4)
    s = snow * smooth(0.45, 0.62, fbm(x * 0.6 + 7.0, d * 0.8, 4))
    al = 0.06 + 0.05 * rows + 0.55 * s
    return (al * amb[0] * tr + hz_col[0] * (1 - tr), al * amb[1] * tr + hz_col[1] * (1 - tr),
            al * amb[2] * tr + hz_col[2] * (1 - tr))

@nb.njit(fastmath=True)
def reed_row(azd, eld, pixd, dr, row, t_sec):
    """one row of reeds at dr metres: coverage of this pixel (stalks + feathery plumes)"""
    x = math.radians(azd) * dr                                  # metres along the row
    z = dr * math.tan(math.radians(eld)) + 1.6                  # height above the ground at the row, m
    if z < -0.05: return 1.0                                    # below the ground line: solid (the base of the bed)
    fp = dr * math.radians(pixd)                                # metres per pixel here
    sp = 0.011 + 0.004 * row                                    # a stalk every ~1-2 cm
    i0 = math.floor(x / sp)
    cov = 0.0
    # the bed: thick at the bottom (dry leaves, broken stalks), thinning upwards
    dens = smooth(0.32, 0.0, z) * 0.85
    cov = max(cov, dens * (0.6 + 0.4 * vn(x * 25.0 + row * 9.0, z * 9.0 + row)))
    wind = 0.10 * math.sin(t_sec * 0.9 + x * 0.6) + 0.05 * math.sin(t_sec * 2.3 + x * 2.1)
    for k in range(-4, 5):
        i = i0 + k
        hr = hsh2(i * 1.0, row * 31.0 + 7.0)
        clump = 0.55 + 0.6 * vn(i * sp * 2.2 + row * 5.0, 3.0)
        h = (0.35 + 0.65 * hr) * clump                         # 0.2 … 1.15 m
        if hr > 0.95: h += 0.35                                 # a few taller ones
        if z > h + 0.35: continue
        lean = (hsh2(i * 1.0, row * 17.0) - 0.5) * 0.035 + wind * 0.16
        uz = max(0.0, min(z, h))
        xc = (i + 0.5) * sp + lean * uz * uz / max(h, 0.3)      # bends more towards the top
        dx = abs(x - xc)
        if z <= h:
            w = 0.0035 * (1.0 - 0.5 * z / h) + 0.0005
            c = sat((w - dx) / fp + 0.5)
            cov = max(cov, c)
        # the plume (Phragmites panicle): a compact drooping tuft at the top, hairy at the edges
        if hsh2(i * 5.0, row * 13.0 + 1.0) > 0.4 and z > h - 0.22 and z < h + 0.03:
            u = (z - (h - 0.22)) / 0.25
            sg = 1.0 if lean >= 0 else -1.0
            px = xc + lean * 0.2 + 0.012 * sg * u * u
            wdt = 0.013 * math.sin(math.pi * min(1.0, u * 1.08)) ** 0.7 + 0.0015
            edge = (wdt - abs(x - px)) / fp
            fe = vn(x * 420.0 + i * 3.1, z * 160.0)
            c = sat(edge + 0.5) * (0.85 + 0.15 * fe)
            c = max(c, sat(edge * 0.35 + 1.2) * 0.45 * fe * fe)
            cov = max(cov, c)
        if cov >= 0.999: return 1.0
    return cov

@nb.njit(fastmath=True)
def near_bank(azd, eld, pixd, amb, snow, t_sec):
    """the cape we stand on: a dense bed of last year's reeds at its edge (four rows, stalks, leaves, plumes),
    dry and dark against the water. Returns (coverage, r, g, b)."""
    nd = near_dist(azd) * 1000.0
    if eld > 1.5: return 0.0, 0.0, 0.0, 0.0
    tot = 0.0
    for row in range(4):
        dr = nd * (1.25 + 0.3 * row)
        c = reed_row(azd, eld, pixd, dr, row, t_sec)
        tot = 1.0 - (1.0 - tot) * (1.0 - c)
        if tot > 0.999: break
    if tot <= 0: return 0.0, 0.0, 0.0, 0.0
    # straw colour, very dark against the evening light (we see the shaded side); a little snow at the base
    al = 0.022 + 0.01 * snow * smooth(-0.6, -2.5, eld)
    return tot, al * amb[0] * 1.1, al * amb[1], al * amb[2] * 0.85

@nb.njit(fastmath=True)
def town_px(town, tid, u, v, lights_on, t_sec, scale):
    """sample the town sprite (premultiplied linear albedo + alpha) and its lights at texel (u, v);
    scale = sprite texels per screen pixel (the lights are drawn at least ~1 px wide)"""
    i = int(u); j = int(v); fx = u - i; fy = v - j
    w00 = (1 - fx) * (1 - fy); w10 = fx * (1 - fy); w01 = (1 - fx) * fy; w11 = fx * fy
    cr = town[j, i, 0] * w00 + town[j, i + 1, 0] * w10 + town[j + 1, i, 0] * w01 + town[j + 1, i + 1, 0] * w11
    cg = town[j, i, 1] * w00 + town[j, i + 1, 1] * w10 + town[j + 1, i, 1] * w01 + town[j + 1, i + 1, 1] * w11
    cb = town[j, i, 2] * w00 + town[j, i + 1, 2] * w10 + town[j + 1, i, 2] * w01 + town[j + 1, i + 1, 2] * w11
    ca = town[j, i, 3] * w00 + town[j, i + 1, 3] * w10 + town[j + 1, i, 3] * w01 + town[j + 1, i + 1, 3] * w11
    er = 0.0; eg = 0.0; eb = 0.0
    if lights_on > 0:
        # the lights: the nearest texels' ids (no blending of ids); a light is on when lights_on passes its threshold
        for jj in range(2):
            for ii in range(2):
                idv = tid[j + jj, i + ii]
                if idv == 0: continue
                w = w00 if (ii == 0 and jj == 0) else (w10 if jj == 0 else (w01 if ii == 0 else w11))
                hcode = hsh(float(idv))
                kind = idv % 8
                if kind == 7:          # a street light: sodium or LED
                    thr = 0.08 + 0.04 * hcode
                    on = smooth(thr, thr + 0.03, lights_on)
                    if hcode < 0.6: lr, lg, lb = 9.0, 4.6, 1.3
                    else: lr, lg, lb = 6.0, 6.2, 6.6
                elif kind == 6:        # the mast's red light: blinks
                    on = 1.0 if (t_sec * 0.8 + hcode) % 1.0 < 0.5 else 0.08
                    lr, lg, lb = 6.0, 0.25, 0.15
                elif kind == 5:        # the church: floodlit dome
                    on = smooth(0.25, 0.32, lights_on)
                    lr, lg, lb = 0.9, 0.75, 0.45
                else:                  # a window
                    thr = 0.05 + 0.85 * hcode
                    on = smooth(thr, thr + 0.06, lights_on)
                    c2 = hsh(float(idv) * 1.7)
                    if c2 < 0.55: lr, lg, lb = 1.6, 0.95, 0.42     # warm
                    elif c2 < 0.85: lr, lg, lb = 1.4, 1.15, 0.75   # neutral
                    else:
                        fl = 0.75 + 0.25 * math.sin(t_sec * (6.0 + 9.0 * c2) + idv)   # a TV
                        lr, lg, lb = 0.55 * fl, 0.75 * fl, 1.3 * fl
                k = on * w
                er += lr * k; eg += lg * k; eb += lb * k
    return cr, cg, cb, ca, er, eg, eb

@nb.njit(fastmath=True)
def water(az, el, d, sky, trv, az0, az1, el0, el1, sun_az, sun_el, esun, town, tid, t_az0, t_el1, t_res, town_k,
          lights_on, t_sec, amb, hz_col, ripple, cl_a, cl_b, wind_t, cl_cov, cl_cir, T, sx, sy, sz, amb_up, pixd, lamp_k, mk):
    """a calm reservoir: the reflection of the sky, the Sun's glitter, the town and its lights; ripples grow nearer"""
    u = az * d * 1000.0; v = d * 1000.0                        # metres across / along the view
    pr = math.radians(pixd)
    fv = d * d * 1000.0 / H_OBS * pr                           # the pixel's footprint along the view, m
    slope = 0.0; lost = 0.0
    for k in range(6):
        lam = 9.0 * 0.5 ** k
        amp = ripple * 0.66 ** k
        vis = smooth(0.8, 3.0, lam / fv)
        nz = vn(u / (lam * 4.0) + t_sec * 0.11 * (k + 1) + k * 7.3, v / lam - t_sec * (0.55 + 0.3 * k)) - 0.5
        slope += nz * amp * 2.0 * vis
        lost += (amp * 0.58) ** 2 * (1 - vis)
    sl = math.sqrt(lost)
    er = -el + 2.0 * slope
    er = max(er, 0.0004)
    ea = az
    r, g, b = sky_at(sky, ea, er, az0, az1, el0, el1)
    r, g, b = add_sun(r, g, b, ea, er, sun_az, sun_el, esun * (1.0 - smooth(0.0015, 0.006, sl)), trv, az0, az1, el0, el1, pixd * 1.6)
    r, g, b = clouds(r, g, b, ea, er, cl_a, cl_b, wind_t, cl_cov, cl_cir, T, sx, sy, sz, esun, amb_up, trv, az0, az1, el0, el1, mk)
    # the far skyline in the mirror
    hz, hd = hills(math.degrees(ea))
    if math.degrees(er) < hz:
        lr, lg, lb = land_col(math.degrees(ea), math.degrees(er), hz, hd, amb, hz_col, 0.0)
        r, g, b = lr, lg, lb
    # the town in the mirror
    if town_k > 0:
        ed = math.degrees(math.atan(-math.tan(el) - 2.0 * H_OBS / D_BANK + 2.0 * slope * 0.5))
        u = (math.degrees(ea) - t_az0) / t_res; v = (t_el1 - ed) / t_res
        th, tw = town.shape[0], town.shape[1]
        if 0 <= u < tw - 1 and 0 <= v < th - 1:
            cr, cg, cb, ca, er_, eg_, eb_ = town_px(town, tid, u, v, lights_on, t_sec, 1.0)
            if ca > 0:
                tr = math.exp(-D_BANK / 14.0)
                cr = cr * amb[0] * 0.3 * tr + hz_col[0] * (1 - tr) * ca + er_ * lamp_k * 0.8
                cg = cg * amb[1] * 0.3 * tr + hz_col[1] * (1 - tr) * ca + eg_ * lamp_k * 0.8
                cb = cb * amb[2] * 0.3 * tr + hz_col[2] * (1 - tr) * ca + eb_ * lamp_k * 0.8
                ca *= town_k
                r = r * (1 - ca) + cr * town_k; g = g * (1 - ca) + cg * town_k; b = b * (1 - ca) + cb * town_k
    # the Sun's glitter from the unresolved waves: a blurred image of the disc, spread over ~2 sigma
    sg = 2.0 * sl + 0.004
    das = az - sun_az
    if das > math.pi: das -= 2 * math.pi
    if das < -math.pi: das += 2 * math.pi
    de = -el - sun_el - 0.006
    gl = math.exp(-(de * de) / (2 * sg * sg) - (das * math.cos(el)) ** 2 / (2 * (sg * 0.3) ** 2)) / (2 * math.pi * sg * sg * 0.3) * 6.8e-5
    if gl > 1e-7 and sun_el > -0.02:
        tr_, tg_, tb_ = sky_at(trv, sun_az, max(sun_el, 0.001), az0, az1, el0, el1)
        # broken into sparkles by the waves
        spk = hsh2(math.floor(az / (pr * 1.5)), math.floor(el / pr + t_sec * 9.0))
        kk = esun * SUN_RAD * gl * 2.5 * (0.15 + 3.0 * spk ** 5)
        r += tr_ * kk; g += tg_ * kk * 0.97; b += tb_ * kk * 0.92
    # Fresnel (Schlick, n = 1.33) at the reflected angle; the water itself is dark
    c = math.sin(max(-el, 0.0005))
    F = 0.02 + 0.98 * (1 - c) ** 5
    F = max(F, 0.3) * (1.0 / (1.0 + 70.0 * sl))
    wr = amb[0] * 0.012; wg = amb[1] * 0.018; wb = amb[2] * 0.020
    # the haze between us and the water
    tr = math.exp(-d / 9.0)
    return ((r * F + wr) * tr + hz_col[0] * (1 - tr), (g * F + wg) * tr + hz_col[1] * (1 - tr),
            (b * F + wb) * tr + hz_col[2] * (1 - tr))

# ------------------------------------------------------------------ the Python side
_C = {}
def od_lut():
    if 'T' not in _C: _C['T'] = make_od_lut()
    return _C['T']

def cloud_tex(seed, aniso=1.0, n=1024):
    """a tileable fbm-like field (0..1) by spectral synthesis (periodic by construction), cached in work/sunset;
    aniso > 1 stretches the features along the first axis (streaks)"""
    p = os.path.join(WORK, f'clf_{seed}_{aniso:.1f}.npy')
    if os.path.exists(p): return np.load(p)
    rng = np.random.default_rng(seed)
    wn = rng.normal(size=(n, n))
    fy = np.fft.fftfreq(n)[:, None]; fx = np.fft.fftfreq(n)[None, :]
    f = np.sqrt((fy * aniso) ** 2 + fx ** 2)
    f[0, 0] = 1.0
    spec = np.fft.fft2(wn) / f ** 1.35 * (1 - np.exp(-(f * n / 6.0) ** 2))
    spec[0, 0] = 0
    spec *= np.exp(-(f * n / 380.0) ** 2)            # no detail finer than ~3 texels
    a = np.real(np.fft.ifft2(spec)).astype(np.float32)
    a = (a - a.mean()) / a.std()
    a = 1.0 / (1.0 + np.exp(-a * 1.3))               # a soft 0..1
    a = (a - a.min()) / (a.max() - a.min())
    os.makedirs(WORK, exist_ok=True); np.save(p, a.astype(np.float32))
    return a.astype(np.float32)

def sun_local(alt, az):
    a, z = math.radians(alt), math.radians(az)
    return np.array([math.sin(z) * math.cos(a), math.cos(z) * math.cos(a), math.sin(a)])

def sky_point(alt, az, sun_alt, sun_az, mk=1.0):
    """one sky sample (for the ambient light)"""
    out = np.zeros((2, 2, 3)); trv = np.zeros((2, 2, 3))
    s = sun_local(sun_alt, sun_az)
    a = math.radians(az); e = math.radians(alt)
    k_sky(out, trv, a, a + 1e-4, e, e + 1e-4, s[0], s[1], s[2], od_lut(), H_OBS, 0.76, mk)
    return out[0, 0]

def frame_bounds(yaw, pitch, fovk):
    """(az0, az1, el0, el1) in radians covering the frame (+ the mirrored part for the water)"""
    xs = np.array([0, W / 2, W, 0, W, 0, W / 2, W, 0, W]); ys = np.array([0, 0, 0, H / 2, H / 2, H, H, H, H * 0.75, H * 0.75])
    cy, sy_ = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch)
    f = np.array([sy_ * cp, cy * cp, sp]); r = np.array([cy, -sy_, 0.0]); u = np.cross(r, f)
    a = (xs - W / 2) / fovk; b = (ys - H / 2) / fovk
    d = f[None] + r[None] * a[:, None] - u[None] * b[:, None]
    d /= np.linalg.norm(d, axis=1)[:, None]
    az = np.arctan2(d[:, 0], d[:, 1]); az = np.where(az < yaw - math.pi, az + 2 * math.pi, az)
    el = np.arcsin(d[:, 2])
    pad = 0.06
    el_hi = max(el.max(), -el.min(), 0.05) + pad
    return az.min() - pad - 0.04, az.max() + pad + 0.04, min(el.min(), -0.05) - pad, el_hi

def render(cam, sun_alt, sun_az, t_sec, town=None, tid=None, town_meta=None, clouds_cov=(0.5, 0.35), wind_t=0.0,
           snow=0.4, ripple=0.012, lights_on=0.0, esun=20.0, sky_res=(200, 360), cl=None, lamp_k=0.06, reeds=1.0, mk=1.0, skym=False):
    """cam = (yaw_deg, pitch_deg, vfov_deg). Returns the HDR image and a dict of extras"""
    yaw, pitch, vfov = math.radians(cam[0]), math.radians(cam[1]), cam[2]
    fovk = (H / 2) / math.tan(math.radians(vfov) / 2)
    az0, az1, el0, el1 = frame_bounds(yaw, pitch, fovk)
    s = sun_local(sun_alt, sun_az)
    T = od_lut()
    nx, ny = sky_res
    sky = np.zeros((ny, nx, 3)); trv = np.zeros((ny, nx, 3))
    k_sky(sky, trv, az0, az1, el0, el1, s[0], s[1], s[2], T, H_OBS, 0.76, mk)
    sky *= esun
    # ambient: the sky behind the camera (it lights the facades and the ground we see), and the zenith
    back = (sky_point(12.0, cam[0] + 180.0, sun_alt, sun_az, mk) * 0.6 + sky_point(45.0, cam[0] + 180, sun_alt, sun_az, mk) * 0.4) * esun
    zen = sky_point(89.0, cam[0], sun_alt, sun_az, mk) * esun
    side = (sky_point(20.0, cam[0] + 90.0, sun_alt, sun_az, mk) + sky_point(20.0, cam[0] - 90.0, sun_alt, sun_az, mk)) * 0.5 * esun
    amb_f = (back * 0.5 + zen * 0.3 + side * 0.2) * math.pi * 1.2
    # direct sunlight on the ground (when the Sun is up): it lights the snow and the flat ground from the front a little
    if sun_alt > -0.8:
        tsun = np.array([math.exp(-(BR[c] * 1.0) * 0) for c in range(3)])
        k = max(0.0, math.sin(math.radians(max(sun_alt, 0.0)))) * 0.35
        trs = np.zeros(3)
        for c in range(3):
            trs[c] = trans_to_sun(T, 0.0, 0.0, RE + H_OBS, s[0], s[1], s[2], c, mk)
        amb_f = amb_f + trs * esun * 0.35 * k * 3.0
    amb_up = zen * math.pi * 0.9 + back * 0.6
    # the haze colour: the sky just above the horizon in the camera's direction
    hz = sky_point(1.2, cam[0], sun_alt, sun_az, mk) * esun * 0.92
    if cl is None: cl = (cloud_tex(11, 1.0), cloud_tex(23, 5.0))
    if town is None:
        town = np.zeros((2, 2, 4), np.float32); tid = np.zeros((2, 2), np.uint16); meta = (0.0, 0.0, 1.0); tk = 0.0
    else:
        meta = town_meta; tk = 1.0
    img = np.zeros((H, W, 3), np.float32)
    skm = np.zeros((H, W), np.float32)
    k_frame(img, yaw, pitch, fovk, sky, trv, az0, az1, el0, el1, math.radians(sun_az), math.radians(sun_alt), esun,
            amb_f, amb_up, hz, cl[0], cl[1], wind_t, clouds_cov[0], clouds_cov[1],
            town, tid, meta[0], meta[1], meta[2], tk, lights_on, t_sec, snow, ripple, T, s[0], s[1], s[2], lamp_k, reeds, mk, skm)
    return img, dict(fovk=fovk, hz=hz, amb=amb_f, skym=skm)

def to_screen(cam, alt, az):
    """(x, y) on the screen of a direction, or None"""
    yaw, pitch, vfov = math.radians(cam[0]), math.radians(cam[1]), cam[2]
    fovk = (H / 2) / math.tan(math.radians(vfov) / 2)
    cy, sy_ = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch)
    f = np.array([sy_ * cp, cy * cp, sp]); r = np.array([cy, -sy_, 0.0]); u = np.cross(r, f)
    d = sun_local(alt, az)
    z = d @ f
    if z <= 0.01: return None
    return W / 2 + fovk * (d @ r) / z, H / 2 - fovk * (d @ u) / z
