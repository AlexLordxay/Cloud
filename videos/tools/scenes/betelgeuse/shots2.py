# «Бетельгейзе» (long version) — the five added shots (video time t):
#   13.5–20.9  the Great Dimming on the sky: Betelgeuse fades from ~0.5 to ~1.6 (as faint as Bellatrix), Oct 2019 → Feb 2020
#   20.9–27.9  the surface mass ejection: hot gas leaves the southern hemisphere and cools into a dust cloud (Hubble,
#              Dupree et al. 2022)
#   27.9–32.27 the companion Siwarha (Howell et al. 2025): ~1.5 M☉, inside Betelgeuse's extended atmosphere, ~2.4 R*
#   37.7–43.94 neutrinos cross the Earth; detectors (Super-Kamiokande, Gran Sasso) light up hours before the flash
#   53.49–60.9 what remains: a neutron star (~20 km, ~1.4 M☉) inside the expanding remnant
import math, os
import numpy as np
import cv2
from PIL import Image
import frames as F
from frames import (W, H, FPS, cl, sm, ease, lerp, ground, plate, _plate_point, _hip, star_cam, star_img, proj3, ST,
                    RB_AU, bloom, tonemap, glare, splat, nrm, BETEL_V, to_enu, project, ring)
from common import STAR_V, STAR_ID, bv_rgb, D2R, TOOLS

def LAB(t, d):
    F.LABELS[str(round(t * FPS))] = d

# ------------------------------------------------------------------ 1. the dimming, on the sky
_BEL_V = _hip(25336)
MONTHS = ['жовтень 2019', 'листопад 2019', 'грудень 2019', 'січень 2020', 'лютий 2020']
def shot_dim_sky(t):
    k = (t - 13.5) / 7.4
    bx, by = _plate_point('now', BETEL_V); lx, ly = _plate_point('now', _BEL_V)
    cx, cy = (bx + lx) / 2, (by + ly) / 2 + 0.07
    # AAVSO V: ~0.5 in Oct 2019, ~1.1 in Dec, ~1.6 on 7–13 Feb 2020 (as faint as Bellatrix, 1.64)
    f = sm((t - 14.4) / 5.0)
    bmag = lerp(0.50, 1.62, f)
    y, b, to_out = ground('now', zoom=1.6 + 0.2 * ease(k), cx=cx, cy=cy, I=0.0, betel='normal', expo=1.6, bmag=bmag,
                          stars=1.7, orion=0.55, marker=sm((t - 13.8) / 0.5))
    lo, lo_y, _ = to_out(to_enu(plate('now')['M'], _BEL_V))
    ring(y, float(lo[0]), float(lo_y[0]), 46 * 1.26, sm((t - 16.0) / 0.5) * 0.8, (0.55, 0.7, 1.0))
    m = min(4, int(f * 4.999))
    LAB(t, {'betel': [b[0], b[1], sm((t - 13.9) / 0.5)], 'bel': [float(lo[0]), float(lo_y[0]), sm((t - 16.0) / 0.5)],
            'date': [W / 2, 560.0, sm((t - 14.0) / 0.4) * (1 - sm((t - 20.6) / 0.3)), MONTHS[m] + '   ·   ' + f'{bmag:.1f}'.replace('.', ',') + ' зор. вел.']})
    return np.clip(y, 0, 1)

# ------------------------------------------------------------------ 2. the ejection and the dust cloud
def shot_dim_star(t):
    k = (t - 20.9) / 7.0
    cam, fw, rt, up = star_cam(lerp(3.6, 3.3, ease(k)), 200 + 6 * k, 8)
    # the cloud in front of the southern (lower) part of the disc, a little toward us
    d = nrm(-fw * 0.85 - up * 0.47 - rt * 0.22)
    ph = cl((t - 20.9) / 6.3) ** 0.85
    img, al = star_img(cam, fw, rt, up, 50, 1.0, 80 + t * 1.2, bright=1.0, stars=0.9, sme=max(ph, 1e-3), sme_dir=d)
    img = bloom(img, 0.08, (6, 30, 120))
    return tonemap(img, expo=F.STAR_EXPO, presat=1.25)

# ------------------------------------------------------------------ 3. the companion
SIW_A = 2.45          # orbit radius in Betelgeuse radii (~8–9 AU)
def shot_companion(t):
    k = (t - 27.9) / 4.37
    cam, fw, rt, up = star_cam(lerp(6.3, 5.9, ease(k)), 150 + 8 * k, 16)
    fov = 52
    img, al = star_img(cam, fw, rt, up, fov, 1.0, 120 + t * 1.2, bright=1.0, stars=1.0)
    # the orbit's plane holds the screen's vertical (so the 2.45-R orbit fits the tall frame), tilted toward us
    cam0, fw0, rt0, up0 = star_cam(6.3, 150, 16)
    e1 = up0; e2 = nrm(-fw0 * 0.9 + rt0 * 0.45)
    def opos(th):
        return SIW_A * (math.cos(th) * e1 + math.sin(th) * e2)
    th0 = math.radians(142 + 14 * k)
    def hidden(p):
        dv = p - cam; L = np.linalg.norm(dv); dn = dv / L; bq = dn @ cam; dsc = bq * bq - (cam @ cam - 1.0)
        return dsc > 0 and (-bq - math.sqrt(dsc)) < L
    lay = np.zeros((H, W, 3), np.float32)
    ths = np.linspace(0, 2 * math.pi, 361)
    P = np.array([opos(a) for a in ths])
    x, y, z = proj3(cam, fw, rt, up, fov, P)
    oa = sm((t - 28.3) / 0.6) * 0.55
    for j in range(len(ths) - 1):
        if (j // 4) % 2 or z[j] <= 0 or hidden(P[j]): continue
        cv2.line(lay, (int(x[j] * 4), int(y[j] * 4)), (int(x[j + 1] * 4), int(y[j + 1] * 4)), (0.55 * oa, 0.7 * oa, 1.0 * oa), 2, cv2.LINE_AA, 2)
    # the wake: a glowing trail behind the companion in Betelgeuse's gas
    for j in range(46):
        p = opos(th0 - math.radians(j * 1.1)); px, py, pz = proj3(cam, fw, rt, up, fov, p)
        if hidden(p) or pz[0] <= 0: continue
        w = (1 - j / 46) ** 2 * 0.7
        cv2.circle(lay, (int(px[0] * 4), int(py[0] * 4)), int(4 * (7 + j * 0.45)), (1.0 * w * 0.22, 0.62 * w * 0.22, 0.32 * w * 0.22), -1, cv2.LINE_AA, 2)
    img = img + cv2.GaussianBlur(lay, (0, 0), 2.0)
    pc = opos(th0); cx_, cy_, cz_ = proj3(cam, fw, rt, up, fov, pc)
    vis = not hidden(pc)
    if vis:
        glare(img, float(cx_[0]), float(cy_[0]), 650.0, (0.72, 0.84, 1.0), H, spikes=True, scale=1.0)
    img = bloom(img, 0.08, (6, 30, 120))
    LAB(t, {'siw': [float(cx_[0]), float(cy_[0]), sm((t - 28.6) / 0.5) * (1.0 if vis else 0.0)]})
    return tonemap(img, expo=F.STAR_EXPO, presat=1.25)

# ------------------------------------------------------------------ 4. neutrinos through the Earth
_ET = None
def _earth_tex():
    global _ET
    if _ET is None:
        tdir = os.path.join(TOOLS, '..', '..', 'planetarium', 'textures')
        day = np.asarray(Image.open(os.path.join(tdir, 'earth_day.jpg')).convert('RGB'), np.float32) / 255
        night = np.asarray(Image.open(os.path.join(tdir, 'earth_night.jpg')).convert('RGB').resize((day.shape[1], day.shape[0])), np.float32) / 255
        clouds = np.asarray(Image.open(os.path.join(tdir, 'earth_clouds.png')).convert('L').resize((day.shape[1], day.shape[0])), np.float32) / 255
        _ET = (day ** 2.2, night ** 2.2, clouds)
    return _ET

def _ll(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])

DETECTORS = [('sk', 36.43, 137.31), ('lngs', 42.45, 13.57)]
_rng = np.random.default_rng(31)
NU = _rng.uniform(-1.6, 1.6, (260, 2)); NU_PH = _rng.uniform(0, 1, 260); NU_SP = _rng.uniform(0.7, 1.3, 260)

def shot_neutrino(t):
    k = (t - 37.7) / 6.24
    day, night, clouds = _earth_tex()
    # the Earth (radius 1) seen from the direction of lat 38° N, lon 76° E, slowly turning
    rot = math.radians(6 * k)
    cdir = _ll(38, 76)
    cam = cdir * lerp(3.15, 2.95, ease(k))
    fw = nrm(-cam); east = nrm(np.cross([0, 0, 1], cdir)); up = nrm(east * 0.92 + np.array([0, 0, 1.0]) * 0.40); up = nrm(up - fw * (up @ fw)); rt = np.cross(fw, up)
    fov = 50
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx + 0.5 - W / 2) / f; dy = -(yy + 0.5 - H / 2) / f
    D = fw[None, None, :] + rt[None, None, :] * dx[..., None] + up[None, None, :] * dy[..., None]
    D /= np.linalg.norm(D, axis=2, keepdims=True)
    b = D @ cam; c = cam @ cam - 1.0; disc = b * b - c
    hit = disc > 0
    tt = -b - np.sqrt(np.maximum(disc, 0))
    P = cam[None, None, :] + D * tt[..., None]
    sun = nrm(np.array([-0.2, 0.9, 0.35]) @ np.eye(3))
    sun = nrm(-rt * 0.85 + up * 0.25 + fw * -0.1 + 0.0)
    lat = np.degrees(np.arcsin(np.clip(P[..., 2], -1, 1)))
    lon = np.degrees(np.arctan2(P[..., 1], P[..., 0])) - math.degrees(rot)
    u = ((lon + 180) / 360) % 1.0; v = (90 - lat) / 180
    th_, tw_ = clouds.shape
    iu = np.clip((u * tw_).astype(int), 0, tw_ - 1); iv = np.clip((v * th_).astype(int), 0, th_ - 1)
    dcol = day[iv, iu]; ncol = night[iv, iu]; cld = clouds[iv, iu]
    ndl = np.clip(P @ sun, -1, 1)
    lit = np.clip(ndl * 1.2 + 0.08, 0, 1)
    surf = dcol * (1 - cld[..., None] * 0.85) + cld[..., None] * 0.95
    img = surf * lit[..., None] * 1.6 + ncol * np.clip(-ndl * 4, 0, 1)[..., None] * (1 - cld[..., None]) * np.array([1.6, 1.25, 0.7]) * 0.9
    img = np.where(hit[..., None], img, 0.0).astype(np.float32)
    # atmosphere limb
    imp = np.sqrt(np.maximum(cam @ cam - b * b, 0))
    rim = np.exp(-np.abs(imp - 1.0) / 0.018) * np.clip((D @ sun) * 0.5 + 0.6, 0.1, 1.0)
    img += (rim * 0.55)[..., None] * np.array([0.35, 0.6, 1.0], np.float32)
    # background stars
    sl = np.zeros((H, W, 3), np.float32)
    rs = np.random.default_rng(4); n = 2500
    sx_ = rs.uniform(0, W, n); sy_ = rs.uniform(0, H, n); sf = rs.pareto(1.6, n) * 0.25 + 0.05
    splat(sl, sx_, sy_, sf, np.ones((n, 3)), 0.8)
    img += sl * (~hit)[..., None]
    # neutrino streaks: from the upper right (Betelgeuse's direction), straight through the planet
    nd = np.array([-0.62, 0.78])                  # screen direction of travel (down-left)
    nd /= np.linalg.norm(nd); perp = np.array([nd[1], -nd[0]])
    lay = np.zeros((H, W), np.float32)
    a_nu = sm((t - 37.9) / 0.6)
    for i in range(len(NU)):
        off = NU[i, 0] * 0.5 * W; s = ((t * 0.9 * NU_SP[i] + NU_PH[i]) % 1.0) * 2.6 - 0.8
        c0 = np.array([W / 2, H / 2]) + perp * off + nd * (s * H)
        p0 = c0 - nd * 70; p1 = c0 + nd * 70
        cv2.line(lay, (int(p0[0] * 4), int(p0[1] * 4)), (int(p1[0] * 4), int(p1[1] * 4)), 1.0, 2, cv2.LINE_AA, 2)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.2)
    img += (lay * a_nu * 0.22)[..., None] * np.array([0.6, 0.85, 1.0], np.float32)
    # the detectors light up (rings of light) once the burst arrives
    lab = {}
    for i, (key, la, lo) in enumerate(DETECTORS):
        p = _ll(la, lo + math.degrees(rot))
        px, py, pz = proj3(cam, fw, rt, up, fov, p)
        facing = float(p @ nrm(cam - p)) > 0.05
        if not facing: continue
        tf = t - (40.3 + 0.25 * i)
        if tf > 0:
            pulse = math.exp(-((tf % 0.8)) / 0.25)
            glare(img, float(px[0]), float(py[0]), 420.0 * (0.4 + pulse), (0.6, 0.85, 1.0), H, spikes=False, scale=0.8)
            ring(img, float(px[0]), float(py[0]), 14 + 50 * (tf % 0.8), 2.6 * (1 - (tf % 0.8) / 0.8), (0.6, 0.85, 1.0))
        lab[key] = [float(px[0]), float(py[0]), sm((t - 40.4 - 0.25 * i) / 0.4)]
    LAB(t, lab)
    img = bloom(img, 0.06, (4, 16, 50))
    return tonemap(img, expo=1.1, presat=1.15)

# ------------------------------------------------------------------ 5. the neutron star in the remnant
def _ns_close(t):
    # the neutron star up close: a hot blue-white ball, dipole field lines, two beams sweeping round (a pulsar)
    k = (t - 57.3) / 3.6
    img = np.zeros((H, W, 3), np.float32)
    rs = np.random.default_rng(9); n = 2200
    splat(img, rs.uniform(0, W, n), rs.uniform(0, H, n), rs.pareto(1.6, n) * 0.25 + 0.05, np.ones((n, 3)), 0.8)
    cx, cy = W / 2, H * 0.47; R = 150 * (1 + 0.08 * ease(k))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xx - cx) / R; Y = (yy - cy) / R; rr = np.sqrt(X * X + Y * Y)
    inside = rr < 1
    nz = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    tex = cv2.resize(np.random.default_rng(3).random((24, 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    shade = (0.55 + 0.45 * nz) * (0.85 + 0.3 * tex)
    img += (inside * shade)[..., None] * np.array([0.75, 0.88, 1.0], np.float32) * 2.2
    img += (np.exp(-np.maximum(rr - 1, 0) / 0.08) * (~inside) * 0.7)[..., None] * np.array([0.5, 0.7, 1.0], np.float32)
    # magnetic dipole field lines r = L sin^2(theta) (axis tilted, rotating)
    tilt = math.radians(25); spin = (t - 57.3) * 2 * math.pi * 0.45
    lay = np.zeros((H, W, 3), np.float32)
    for Lm in (1.6, 2.3, 3.2, 4.4):
        for phi in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            th = np.linspace(math.asin(min(1.0, 1 / math.sqrt(Lm))), math.pi - math.asin(min(1.0, 1 / math.sqrt(Lm))), 120)
            r = Lm * np.sin(th) ** 2
            # local frame: axis z' tilted toward the viewer's x and spinning
            xs = r * np.sin(th) * np.cos(phi + spin); ys = r * np.sin(th) * np.sin(phi + spin); zs = r * np.cos(th)
            X2 = xs * math.cos(tilt) + zs * math.sin(tilt); Z2 = -xs * math.sin(tilt) + zs * math.cos(tilt)
            sx_ = cx + X2 * R; sy_ = cy - Z2 * R
            front = ys < 0
            for j in range(len(th) - 1):
                if (sx_[j] - cx) ** 2 + (sy_[j] - cy) ** 2 < R * R and not front[j]: continue
                cv2.line(lay, (int(sx_[j] * 4), int(sy_[j] * 4)), (int(sx_[j + 1] * 4), int(sy_[j + 1] * 4)), (0.35, 0.55, 1.0), 2, cv2.LINE_AA, 2)
    img += cv2.GaussianBlur(lay, (0, 0), 1.0) * 0.45
    # beams along the magnetic axis, sweeping
    ax = np.array([math.sin(tilt) * math.cos(spin * 0.0) , math.cos(tilt)])
    ang = math.atan2(math.cos(tilt), math.sin(tilt) * math.cos(spin))
    for sgn in (1, -1):
        dxb, dyb = sgn * math.cos(ang), -sgn * math.sin(ang)
        bl = np.zeros((H, W), np.float32)
        p0 = (int(cx * 4), int(cy * 4)); p1 = (int((cx + dxb * 1400) * 4), int((cy + dyb * 1400) * 4))
        cv2.line(bl, p0, p1, 1.0, 36, cv2.LINE_AA, 2)
        bl = cv2.GaussianBlur(bl, (0, 0), 14)
        img += (bl * 0.25)[..., None] * np.array([0.6, 0.8, 1.0], np.float32)
    return bloom(img, 0.08, (4, 18, 60)), (cx, cy + R)

def shot_neutron(t):
    if t < 57.3:
        # the remnant centuries later: glowing filaments round a pulsing point
        k = (t - 53.49) / 3.81
        cam, fw, rt, up = star_cam(lerp(9.4, 8.0, ease(k)), 40 + 8 * k, 12)
        Nn = np.array([2.2, 0.07, 0.05 * k, 1.0])
        out = np.zeros((H // 2, W // 2, 3), np.float32)
        ST.nebula(cam, fw, rt, up, math.radians(50), W // 2, H // 2, Nn, out)
        out = cv2.resize(out, (W, H), interpolation=cv2.INTER_CUBIC)
        pulse = 0.6 + 0.4 * math.cos(t * 2 * math.pi * 3.0)
        glare(out, W / 2, H / 2, 700.0 * pulse, (0.75, 0.88, 1.0), H, spikes=True, scale=1.0)
        out = bloom(out, 0.10, (5, 20, 70))
        LAB(t, {'ns': [W / 2, H / 2, sm((t - 54.0) / 0.5)]})
        y = tonemap(out, expo=0.9, presat=1.6)
        return y
    img, lp = _ns_close(t)
    LAB(t, {})
    return tonemap(img, expo=0.9, presat=1.2)
