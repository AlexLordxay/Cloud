# «Колядка» — assets for the 3D scenes (work/koliadka/assets):
#   mw.jpg     the Milky Way panorama (ESO/S. Brunier, CC BY 4.0; galactic coordinates), pre-blurred so its grain does
#              not swim under a moving camera, 4096×2048
#   stars.bin  float32 rows (x, y, z equatorial J2000 unit vector, flux, r, g, b): the real stars to mag 6 (Yale BSC via
#              d3-celestial) plus faint random ones, denser where the Milky Way is (as sky3.py does)
#   sky.json   the rotation equatorial -> local (east, north, up) for Chornohora on 24.12.2026 19:00 (Kyiv), and where
#              the bright parts of the Milky Way stand then
#   python3 scenes/koliadka/prep.py
import json, math, os
import numpy as np
import cv2, ephem
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(TOOLS, 'work', 'koliadka', 'assets'); os.makedirs(OUT, exist_ok=True)
EQ2GAL = np.array([[-0.0548755604, -0.8734370902, -0.4838350155],
                   [0.4941094279, -0.4448296300, 0.7469822445],
                   [-0.8676661490, -0.1980763734, 0.4559837762]])
LAT, LON = 48.16, 24.50                       # Chornohora, near Pip Ivan
WHEN = '2026/12/24 17:00:00'                  # UTC = 19:00 in Kyiv

def vec(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)

# ---- the panorama
Image.MAX_IMAGE_PIXELS = None
ph = np.asarray(Image.open(os.path.join(TOOLS, 'data', 'sky', 'eso0932a.jpg')).convert('RGB'), np.float32)
ph = cv2.GaussianBlur(ph, (0, 0), 1.6)
ph = cv2.resize(ph, (4096, 2048), interpolation=cv2.INTER_AREA)
Image.fromarray(np.clip(ph, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'mw.jpg'), quality=95)
lum = cv2.resize(ph.mean(-1) / 255.0, (1024, 512), interpolation=cv2.INTER_AREA)

def lum_gal(G):
    b = np.degrees(np.arcsin(np.clip(G[:, 2], -1, 1))); l = np.degrees(np.arctan2(G[:, 1], G[:, 0]))
    fx = ((0.5 - l / 360) * 1024).astype(int) % 1024; fy = np.clip(((90 - b) / 180 * 512).astype(int), 0, 511)
    return lum[fy, fx]

# ---- the stars
def bv_rgb(bv):
    bv = max(-0.4, min(2.0, bv)); t = (bv + 0.4) / 2.4
    stops = [(0.0, (155, 176, 255)), (0.25, (202, 216, 255)), (0.4, (248, 247, 255)), (0.55, (255, 244, 234)),
             (0.7, (255, 210, 161)), (1.0, (255, 150, 85))]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0); return [(c0[i] + (c1[i] - c0[i]) * k) / 255 for i in range(3)]
    return [c / 255 for c in stops[-1][1]]

rows = []
for f in json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))['features']:
    ra, dec = f['geometry']['coordinates']; m = f['properties']['mag']
    try: bv = float(f['properties']['bv'])
    except Exception: bv = 0.6
    v = vec(ra, dec)
    rows.append([*v, 10 ** (-0.4 * (m - 1.0)), *bv_rgb(bv)])
r = np.random.default_rng(7)
n = 260000
V = r.normal(size=(n, 3)); V /= np.linalg.norm(V, axis=1, keepdims=True)
L = lum_gal(V @ EQ2GAL.T)
keep = r.random(n) < 0.05 + 1.5 * L
V = V[keep]
mag = 6.0 + r.random(len(V)) ** 0.6 * 3.0                       # 6..9 mag: the faint dust of stars
t = r.normal(0, 0.15, len(V))
for v, m, tt in zip(V, mag, t):
    rows.append([*v, 10 ** (-0.4 * (m - 1.0)), 1 + tt, 1.0, 1 - tt])
S = np.array(rows, np.float32)
S.tofile(os.path.join(OUT, 'stars.bin'))

# ---- the sky's orientation: equatorial -> east, north, up
o = ephem.Observer(); o.lat, o.lon = str(LAT), str(LON); o.date = WHEN; o.pressure = 0
th = float(o.sidereal_time()); ph_ = math.radians(LAT)
E = [-math.sin(th), math.cos(th), 0.0]
N = [-math.sin(ph_) * math.cos(th), -math.sin(ph_) * math.sin(th), math.cos(ph_)]
U = [math.cos(ph_) * math.cos(th), math.cos(ph_) * math.sin(th), math.sin(ph_)]
M = np.array([E, N, U])                                         # rows: enu = M @ eq
def altaz(ra, dec):
    e, nn, u = M @ vec(ra, dec)
    return round(math.degrees(math.asin(u)), 1), round(math.degrees(math.atan2(e, nn)) % 360, 1)
marks = {'Deneb': (310.36, 45.28), 'Vega': (279.23, 38.78), 'Schedar': (10.13, 56.54), 'Capella': (79.17, 46.0),
         'Mirfak': (51.08, 49.86), 'Betelgeuse': (88.79, 7.41), 'Sirius': (101.29, -16.72), 'Polaris': (37.95, 89.26)}
info = {k: altaz(*v) for k, v in marks.items()}
json.dump({'eq2enu': M.tolist(), 'eq2gal': EQ2GAL.tolist(), 'lat': LAT, 'lon': LON, 'utc': WHEN,
           'altaz': info, 'n_stars': len(S)}, open(os.path.join(OUT, 'sky.json'), 'w'), indent=1)
print(len(S), 'stars'); print(json.dumps(info, ensure_ascii=False))
