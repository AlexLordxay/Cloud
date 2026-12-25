# «Скільки Земля пролетіла за 2026 рік» — the maps, prepared once (work/year2026/*.npy; memory-mapped, shared by the workers).
#   python3 prep.py
# From: NASA Blue Marble / Black Marble (the site's tiles, via scenes/sun_imagine/textures.py), clouds (Solar System Scope,
# CC BY 4.0), the sky: NASA/GSFC SVS Deep Star Maps 2020 (starmap8k.npy), the Milky Way: NASA/JPL-Caltech/R. Hurt (PIA10748).
import os, sys
import numpy as np
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(TOOLS, 'work', 'year2026'); SI = os.path.join(TOOLS, 'work', 'sun_imagine')
TEX = os.path.abspath(os.path.join(TOOLS, '../../planetarium/textures'))
os.makedirs(WORK, exist_ok=True)
def sv(n, a): np.save(os.path.join(WORK, n + '.npy'), np.ascontiguousarray(a)); print(n, a.shape, a.dtype, flush=True)

def half(a):
    return cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)

def day():
    a = np.array(np.load(os.path.join(SI, 'day.npy'), mmap_mode='r'))
    # winter sea ice over the Arctic Ocean (the map has open water and a flat disc round the pole)
    from scipy.ndimage import map_coordinates
    N3 = np.load(os.path.join(WORK, 'noise3.npy')); n = N3.shape[0]; h = 1500; W, H = a.shape[1], a.shape[0]
    lat = 90 - (np.arange(h, dtype=np.float32) + 0.5) / H * 180; la = np.radians(lat)[:, None]; lam = np.linspace(-np.pi, np.pi, W // 4, endpoint=False, dtype=np.float32)[None]
    X = np.stack(np.broadcast_arrays(np.cos(la) * np.cos(lam), np.cos(la) * np.sin(lam), np.sin(la))).astype(np.float32)
    v = sum(w * map_coordinates(N3, (X * f + 2.1) * n % n, order=1, mode='grid-wrap') for f, w in ((1.1, 0.6), (4.0, 0.4)))
    v = cv2.resize(v.astype(np.float32), (W, h), interpolation=cv2.INTER_LINEAR)
    ice = np.clip((lat[:, None] - 74.5 + (v - 0.5) * 22) / 3.0, 0, 1); t = a[:h].astype(np.float32)
    sea = np.clip((t[..., 2] - t[..., 0] * 1.05) / 20, 0, 1); sea = np.maximum(sea, np.clip((lat[:, None] - 83.8) / 0.5, 0, 1)); k = (ice * sea)[..., None]
    a[:h] = (t * (1 - k) + (np.array([214, 224, 233], np.float32) * (0.90 + 0.22 * (v[..., None] - 0.5))) * k).clip(0, 255).astype(np.uint8)
    for l in range(8):
        sv(f'day{l}', a); a = half(a)

def night():
    # city lights in linear light, uint16; every level keeps the energy
    n = np.load(os.path.join(SI, 'night.npy'), mmap_mode='r').astype(np.float32) / 255.0
    n = np.clip(n - 0.045, 0, 1) / 0.955
    a = n ** 2.2
    a = cv2.GaussianBlur(a, (0, 0), 0.7)
    for l in range(8):
        sv(f'night{l}', (np.clip(a, 0, 1) * 65535).astype(np.uint16)); a = half(a)

def clouds(path):
    c = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if c.shape != (4096, 8192): c = cv2.resize(c, (8192, 4096), interpolation=cv2.INTER_CUBIC)
    for l in range(7):
        sv(f'cloud{l}', c); c = half(c)

def galaxy():
    """PIA10748 split for the volume: smooth old-star light, the young arms, the dust (darkness against the smooth light)"""
    g = cv2.imread(os.path.join(TOOLS, 'scenes', 'real_motion', 'assets', 'milkyway_pia10748.jpg'))[..., ::-1].astype(np.float32) / 255
    g = cv2.resize(g, (2400, 2400), interpolation=cv2.INTER_AREA) ** 2.2
    lum = g.mean(-1)
    smooth = cv2.GaussianBlur(g, (0, 0), 26)
    med = cv2.GaussianBlur(lum, (0, 0), 9)
    # dust: where the picture is brown/dark against its neighbourhood
    red = (g[..., 0] - g[..., 2]) / (lum + 0.02)
    dust = np.clip((med - lum) / (med + 0.02), 0, 1) * 1.4 + np.clip(red * 0.9, 0, 0.9) * (lum < med * 1.05)
    yy, xx = (np.mgrid[0:2400, 0:2400].astype(np.float32) + 0.5 - 1200) / 1200
    r = np.hypot(xx, yy)
    dust *= np.clip((r - 0.10) / 0.12, 0, 1) * np.clip((0.95 - r) / 0.2, 0, 1)
    dust = cv2.GaussianBlur(np.clip(dust, 0, 1.5), (0, 0), 1.2)
    arms = np.clip(lum - smooth.mean(-1) * 0.9, 0, None)
    arms3 = np.clip(g - smooth * 0.85, 0, None)
    sv('gal_arms', arms3.astype(np.float32)); sv('gal_dust', dust.astype(np.float32))
    sv('gal_smooth', cv2.resize(smooth, (600, 600), interpolation=cv2.INTER_AREA).astype(np.float32))
    sv('gal_armsb', np.ascontiguousarray(cv2.GaussianBlur(arms3, (0, 0), 6)).astype(np.float32))
    # arm envelope (where young stars live), for procedural detail
    env = cv2.GaussianBlur(arms, (0, 0), 7); env = env / np.percentile(env, 99.7)
    sv('gal_env', np.clip(env, 0, 1.5).astype(np.float32))

def noise3():
    """a tileable 3D fractal noise, 160^3, mean 0.5"""
    from scipy.ndimage import zoom
    n = 160; rng = np.random.default_rng(12); v = np.zeros((n, n, n), np.float32); a = 1.0
    fr = np.fft.fftfreq(n) * n; kk = np.sqrt(fr[:, None, None] ** 2 + fr[None, :, None] ** 2 + fr[None, None, :] ** 2)
    w = rng.standard_normal((n, n, n)); F = np.fft.fftn(w)
    kk[0, 0, 0] = 1; amp = np.where(kk < 4, 0.25 * kk / 4, 1.0) * kk ** (-1.75) * np.exp(-(kk / 75) ** 4); amp[0, 0, 0] = 0
    v = np.real(np.fft.ifftn(F * amp)); v /= v.std()
    # ridged: filaments
    F2 = np.fft.fftn(rng.standard_normal((n, n, n))); r = np.real(np.fft.ifftn(F2 * amp)); r /= r.std()
    rid = 1 - np.abs(r) / 1.2; rid = np.clip(rid, 0, 1)
    sv('noise3', (np.clip(0.5 + v * 0.17, 0, 1)).astype(np.float32)); sv('ridge3', rid.astype(np.float32))

def starmap():
    """NASA/GSFC SVS 4851, Deep Star Maps 2020 (8192 x 4096 EXR, ~130 MB) -> starmap8k.npy; needs: pip install OpenEXR"""
    import subprocess
    exr = os.path.join(WORK, 'starmap_2020_8k.exr')
    if not os.path.exists(exr): subprocess.run(['curl', '-sfL', '-m', '280', '-o', exr, 'https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/starmap_2020_8k.exr'], check=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'OpenEXR'], check=True)
    import OpenEXR
    sv('starmap8k', np.asarray(OpenEXR.File(exr).channels()['RGB'].pixels).astype(np.float16)); os.remove(exr)

def sky():
    if not os.path.exists(os.path.join(WORK, 'starmap8k.npy')): starmap()
    s = np.load(os.path.join(WORK, 'starmap8k.npy')).astype(np.float32)
    # the brightest stars are drawn crisp from the Yale catalogue: compress them here
    m = s.max(-1, keepdims=True)
    lim = 0.10
    k = np.where(m > lim, (lim + (m - lim) * 0.25) / np.maximum(m, 1e-6), 1.0)
    sv('sky', (s * k).astype(np.float32))

if __name__ == '__main__':
    what = sys.argv[1:] or ['day', 'night', 'galaxy', 'sky', 'clouds']
    for w in what:
        if w == 'clouds':
            p = os.path.join(HERE, 'assets', 'clouds_8k.jpg')
            clouds(p if os.path.exists(p) else os.path.join(TEX, 'earth_clouds.png'))
        else: globals()[w]()
