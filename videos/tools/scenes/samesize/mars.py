# Марс: справжня панорама Perseverance (PIA24765) -> погляд на Сонце -> Фобос на тлі Сонця (силует і плями — зі знімка PIA25179, 2.04.2022, сонячний фільтр)
import os, sys, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ecl import E, W, H, sm, F3, K, memo, ease
from kosmos import pk, post
SRC = os.path.join(K, 'src'); PD = 165.0      # пікселів панорами на градус
def pano():
    def g():
        os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 40); a = cv2.imread(os.path.join(SRC, 'PIA24765.jpg'))[..., ::-1]; a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); a = (a.astype(F3) / 255) ** 2.2; return [a, cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)]
    return memo('pano', g)
def phob():
    """з фото: поле відстаней до краю Фобоса (у радіусах Сонця) і карта плям"""
    def g():
        a = cv2.imread(os.path.join(SRC, 'PIA25179.jpg')).astype(F3).max(2); m = a > 110; ys, xs = np.nonzero(m); P = []
        # край Сонця без Фобоса — коло через крайні точки зовнішнього контуру
        c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); q = max(c, key=len)[:, 0].astype(float); (cx, cy), r = cv2.minEnclosingCircle(q.astype(F3)); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; rr = np.hypot(xx - cx, yy - cy) / r; ph = ((a < 60) & (rr < .97)).astype(np.uint8); n, L, s, ce = cv2.connectedComponentsWithStats(ph); k = 1 + s[1:, 4].argmax(); ph = (L == k).astype(np.uint8); d = cv2.distanceTransform(ph, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - ph, cv2.DIST_L2, 5); d = cv2.GaussianBlur(d, (0, 0), 1.6) / r
        rad = np.array([np.median(a[(np.abs(rr - v) < .02) & (ph == 0) & (d < -.02)]) for v in np.linspace(0, .96, 49)]); rat = a / np.interp(rr, np.linspace(0, .96, 49), rad); sp = np.where((rr < .93) & (d < -.03), np.clip((.93 - rat) * 3, 0, 1), 0).astype(F3); sp = cv2.GaussianBlur(sp, (0, 0), .8); print('Сонце на фото: центр', round(cx), round(cy), 'радіус', round(r), '| Фобос', s[k, 2] / 2 / r, s[k, 3] / 2 / r, 'центр', (ce[k][0] - cx) / r, (ce[k][1] - cy) / r); return d.astype(F3), sp, cx, cy, r, ce[k]
    return memo('phob', g)
SUN_AZ, SUN_EL = 9.0, 31.0
def mars(t):
    u = ease((t - 17.55) / 1.55); fv = pk(t, ((16.8, 58), (17.9, 55), (18.7, 34), (19.5, 3.0), (20.1, .86), (21.0, .80), (24.8, .73)), True); w = ease((t - 17.5) / 1.7); az = 3.0 * (1 - w) + SUN_AZ * w + .0; el = -7.0 * (1 - w) + SUN_EL * w; az += 1.2 * (1 - w) * (t - 17); k = (H / 2) / math.tan(math.radians(fv) / 2); yy, xx = np.mgrid[:H, :W].astype(F3); ce = math.cos(math.radians(SUN_EL)); A = az + np.degrees(np.arctan((xx + .5 - W / 2) / k)) / (1 + (1 / ce - 1) * min(1, 6 / fv) * 1.0) ** -1; B = el - np.degrees(np.arctan((yy + .5 - H / 2) / k)); img = np.zeros((H, W, 3), F3); r0 = .1865      # кутовий радіус Сонця, градуси (1,43 а.о.)
    d = np.sqrt((A - SUN_AZ) ** 2 * math.cos(math.radians(SUN_EL)) ** 2 + (B - SUN_EL) ** 2); filt = float(E.sm((9.0 - fv) / 7.6)); h = np.clip(B / 60, 0, 1)[..., None]; sky = F3((.44, .295, .175)) * (1 - h) ** 1.5 + F3((.20, .118, .066)) * (1 - (1 - h) ** 1.5); gl = (1.6 / (1 + (d / 1.1) ** 1.9) + .30 / (1 + (d / 9) ** 1.6))[..., None]; sky = sky * (1 + .25 * gl) + gl * F3((.55, .52, .50)) * .62
    if fv > 12:
        P = pano()[1]; s = PD / 4; X0, YH = 7100 / 4, 640 / 4; mx = (X0 + A * s).astype(F3); my = (YH - B * s).astype(F3); a = cv2.remap(P, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = sm_(( -B + .15) / .9)[..., None]; tint = a * F3((1.02, .95, .88)) * 1.05; top = cv2.GaussianBlur(sky[:, :, 0], (0, 0), 1); img = sky * (1 - m) + tint * m
        hz = np.exp(-np.clip(-B, 0, 90) / 1.6)[..., None] * m * .55; img = img * (1 - hz) + F3((.44, .295, .175)) * hz
    else: img[:] = sky
    img *= (1 - filt) ** 2; e = 1.3 * fv / H
    # диск крізь сонячний фільтр
    D, SP, cx, cy, r, pc = phob(); x = (A - SUN_AZ) * math.cos(math.radians(SUN_EL)) / r0; y = (B - SUN_EL) / r0; rr = np.sqrt(x * x + y * y); px = k * math.radians(r0); dk = np.clip((1 - rr) * px / 1.3 + .5, 0, 1); mu = np.sqrt(np.clip(1 - np.minimum(rr, 1) ** 2, 0, 1)); col = F3((1.0, .335, .085)) * (.50 + .50 * mu[..., None]); col = col * F3((1, 1, 1)); 
    q = (t - 20.15) / 4.15; X, Y = -1.62 + 3.02 * q, .60 - 1.13 * q      # шлях Фобоса по диску (у радіусах Сонця)
    if fv < 4:
        sm_x = (cx + x * r).astype(F3); sm_y = (cy - y * r).astype(F3); spot = cv2.remap(SP, sm_x, sm_y, cv2.INTER_CUBIC, borderValue=0); g = memo('gr', lambda: cv2.GaussianBlur(np.random.default_rng(4).normal(0, 1, (900, 900)).astype(F3), (0, 0), 1.4) * 4); gr = cv2.remap(g, ((x + 1.1) * 400).astype(F3), ((y + 1.1) * 400).astype(F3), cv2.INTER_LINEAR); col = col * (1 - .82 * np.clip(spot, 0, 1) + .022 * gr)[..., None]; ds = cv2.remap(D, (pc[0] + (x - X) * r).astype(F3), (pc[1] - (y - Y) * r).astype(F3), cv2.INTER_CUBIC, borderValue=-1); occ = np.clip(ds * px / 1.4 + .5, 0, 1)
    else: occ = np.zeros_like(rr)
    lum = 30 * (1 - filt) ** 2 + 1.02 * filt; img = img * (1 - dk[..., None]) + (col * lum + F3((1, .98, .95)) * 26 * (1 - filt) ** 3) * dk[..., None] * (1 - occ[..., None] * filt); img += (.05 * filt / (1 + (np.maximum(rr - 1, 0) / .10) ** 1.7) * (rr > 1))[..., None] * F3((1, .38, .10)) * .6
    return post(img, t, bloom=.30 * (1 - filt) + .06, sat=1.04, vig=.25), {'phobos': [float(W / 2 + math.tan(math.radians((SUN_AZ + X * r0 / math.cos(math.radians(SUN_EL))) - az)) * k), float(H / 2 - math.tan(math.radians(SUN_EL + Y * r0 - el)) * k)], 'fv': fv}
def sm_(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
