# «Твій місяць народження» (ч. 1 і 2) — every frame (1080x1920, 30 fps) from real photos (NASA, ESO, Wikimedia).
# Video time = the voice's own time + 0.3 s. Each month: a photo (or two) with a slow push-in (Ken Burns); shots
# dissolve into each other (no dips to black). The hook: a grid of the six months, a highlight runs over the tiles
# like a roulette and lands on the first month, the camera dives into it. The outro: the grid again, all twelve months.
# Labels (screen positions of things captions.py names) go to work/<scene>/labels.json.
#   python3 render.py <1|2> [workers] [frame …]  |  python3 render.py <1|2> still t1 t2 …
import math, os, sys, json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
PART = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] in ('1', '2') else 1
NAME = f'birth_month{PART}'
SC = os.path.join(TOOLS, 'scenes', NAME)
WORK = os.path.join(TOOLS, 'work', NAME); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(SC, 'scene.json'))); DUR = CFG['duration']
W, H, FPS = 1080, 1920, 30
SUN = (243, 185, 100)
FONTS = os.path.join(TOOLS, 'fonts')

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1.0, max(0.0, x)); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, k): return a + (b - a) * k
def month_of(name): return name.rstrip('0123456789')   # 'feb2' -> 'feb'

def font(file, size, wght):
    f = ImageFont.truetype(os.path.join(FONTS, file), size)
    try: f.set_variation_by_axes([wght if a['name'] in (b'Weight', 'Weight') else a['default'] for a in f.get_variation_axes()])
    except Exception: pass
    return f

# ---------------------------------------------------------------- photos
# A photo: file in assets/, the push-in (zoom z0 -> z1 over the cover size, centre c0 -> c1 in 0..1 of the photo),
# gain (exposure, kept <= 1.1 so nothing burns out)
class Photo:
    _cache = {}
    def __init__(self, file, z0=1.0, z1=1.12, c0=(0.5, 0.5), c1=None, gain=1.0, sat=1.0, gamma=1.0, src=None, fit=False):
        # fit: the whole photo across the width (a disc on black space, e.g. the Sun), not cropped to fill the screen
        self.fit = fit
        self.file, self.z0, self.z1, self.c0, self.c1 = file, z0, z1, c0, c1 or c0
        self.gain, self.sat, self.gamma = gain, sat, gamma
        self.src = src or os.path.join(SC, 'assets', file)
        if not os.path.exists(self.src):   # a photo of the other part (the outro's grid)
            self.src = os.path.join(TOOLS, 'scenes', 'birth_month1', 'assets', file)

    def img(self):
        k = self.src
        if k not in Photo._cache:
            im = np.asarray(Image.open(k).convert('RGB'), np.float32) / 255.0
            h, w = im.shape[:2]
            # pre-shrink (area filter: no shimmering stars) so the warp below only ever scales by ~0.8..1.25
            s = self.base(w, h) * max(self.z0, self.z1) * 1.05
            if s < 1.0:
                im = cv2.resize(im, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
            Photo._cache[k] = im
        return Photo._cache[k]

    def base(self, w, h):
        return W / w if self.fit else max(W / w, H / h)

    def view(self, u):
        # u: 0..1 through the shot -> (zoom, centre)
        z = lerp(self.z0, self.z1, u); cx = lerp(self.c0[0], self.c1[0], u); cy = lerp(self.c0[1], self.c1[1], u)
        return z, cx, cy

    def render(self, u):
        im = self.img()
        s, x, y = self.render_geom(u)
        M = np.float32([[s, 0, W / 2 - s * x], [0, s, H / 2 - s * y]])
        out = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC,
                             borderMode=cv2.BORDER_CONSTANT if self.fit else cv2.BORDER_REFLECT, borderValue=(0, 0, 0))
        if self.gamma != 1.0: out = np.power(np.clip(out, 0, 1), self.gamma)
        if self.sat != 1.0:
            l = out.mean(axis=2, keepdims=True); out = l + (out - l) * self.sat
        return np.clip(out * self.gain, 0, 1), (s, x, y)

    def to_screen(self, u, px, py):
        # a point of the photo (pixels of the original file) -> screen
        im = self.img(); h, w = im.shape[:2]
        W0, H0 = Image.open(self.src).size
        s, x, y = self.render_geom(u)
        return W / 2 + s * (px * w / W0 - x), H / 2 + s * (py * h / H0 - y)

    def render_geom(self, u):
        im = self.img(); h, w = im.shape[:2]
        z, cx, cy = self.view(u); s = self.base(w, h) * z
        if self.fit: return s, cx * w, cy * h
        # keep the crop inside the photo (no empty edges)
        hw, hh = W / 2 / s, H / 2 / s
        return s, min(max(cx * w, hw), w - hw), min(max(cy * h, hh), h - hh)

# a soft darkening at the very top and bottom (under the titles and captions) — a gradient, never a band
_YY = np.linspace(0, 1, H, dtype=np.float32)
SHADE = (1 - 0.38 * np.clip((0.27 - _YY) / 0.27, 0, 1) ** 1.6) * (1 - 0.30 * np.clip((_YY - 0.66) / 0.34, 0, 1) ** 1.4)
SHADE = SHADE[:, None, None]

# ---------------------------------------------------------------- the months (part 1)
MONTHS1 = ['Січень', 'Лютий', 'Березень', 'Квітень', 'Травень', 'Червень']
MONTHS2 = ['Липень', 'Серпень', 'Вересень', 'Жовтень', 'Листопад', 'Грудень']
LYRID = (1645, 1305)    # the meteor on ISS030-E-260480 (pixels of the file)

# defaults (part 1); a part may override them
R_T0, R_T1, R_STEPS = 0.25, 3.05, 12          # the roulette
HOOK_Z0, HOOK_Z1 = 3.35, 4.75                  # the dive into the first month
STREAKS = True                                 # a drawn meteor across the screen at each change of month
ZOOM_ALSO = set()                              # shots (besides a new month) that come in with the fly-through
EXTRA = {}                                     # shots that only show on tiles (the other part's months)

def shower_jan(t, a, b):
    return shot_shower(t, a, b, (230.0, 49.0), (215.0, 40.0), 82.0, QUA, roll=0.15, drift=(4, -3)), {}

def orbit_shot(t, a, b): return shot_orbit(t, a, b)
def shower_nov(t, a, b): return shot_storm(t, a, b)

if PART == 1:
    MONTHS = MONTHS1
    # shots: (name, photo, start, end) — they overlap and dissolve
    SHOTS = [
        ('jan', Photo('jan_sun_sdo.jpg', 1.0, 1.28, (0.50, 0.505), (0.50, 0.505), fit=True), 3.3, 12.2),
        ('jan2', shower_jan, 11.6, 17.8),     # Quadrantids: artist's view
        ('feb', Photo('feb_zodiacal_paranal.jpg', 1.0, 1.18, (0.5, 0.78), (0.5, 0.52)), 17.2, 24.8),
        ('feb2', Photo('feb_zodiacal_utah.jpg', 1.05, 1.22, (0.5, 0.62), (0.5, 0.5)), 24.2, 27.9),
        ('mar', Photo('mar_aurora_iss2.jpg', 1.05, 1.25, (0.62, 0.42), (0.55, 0.40)), 27.4, 32.3),
        ('mar2', Photo('mar_aurora_iss3.jpg', 1.0, 1.2, (0.55, 0.45), (0.45, 0.45)), 31.7, 36.9),
        ('apr', Photo('apr_lyrid_iss.jpg', 1.0, 1.9, (0.42, 0.42), (0.386, 0.46)), 36.3, 47.4),
        ('may', Photo('may_halley_1986.jpg', 1.05, 1.3, (0.32, 0.47), (0.40, 0.47)), 46.9, 55.7),
        ('jun', Photo('jun_nlc_kyiv.jpg', 1.0, 1.15, (0.55, 0.45), (0.6, 0.42)), 55.2, 61.8),
        ('jun2', Photo('jun_nlc_iss.jpg', 1.05, 1.25, (0.45, 0.55), (0.55, 0.55)), 61.3, 65.4),
    ]
    TILES = ['jan', 'feb', 'mar', 'apr', 'may', 'jun']     # which shot each tile of the grid shows
    TILE_U = {'jan': 0.0, 'apr': 0.35}
    NO_STREAK = {'apr'}           # the April photo has a real meteor: no drawn one over it
    OUTRO_T0, OUTRO_Z1 = 64.9, 66.1    # the camera pulls back from June into the grid of twelve
    OUT_FOCUS, OUT_LIVE = 5, 'jun2'
    OUT_TILES = TILES + [None] * 6
    OUT_SHOW = (65.25, 0.16)           # the other part's tiles pop in from here, one every 0.16 s
    OUT_END = 73.3                     # the end card (captions.py END_CARD 73.6)
    OUT_RUN = (69.55, 71.35)           # the pointer runs over all twelve in the pause before the question
    OUT_LIGHT = None
else:
    MONTHS = MONTHS2
    R_T0, R_T1 = 0.3, 3.75
    HOOK_Z0, HOOK_Z1 = 4.3, 5.75
    STREAKS = False                    # the author: no meteors across the cuts in part 2
    ZOOM_ALSO = {'jul2', 'jul3'}       # into the centre of the Galaxy: Milky Way -> Spitzer -> Sgr A*
    SHOTS = [
        ('jul', Photo('jul_milkyway_eso.jpg', 1.0, 2.05, (0.5, 0.5), (0.5, 0.5)), 4.2, 9.75),
        ('jul2', Photo('jul_center_spitzer.jpg', 1.0, 2.3, (0.5, 0.5), (0.494, 0.492)), 9.25, 12.55),
        ('jul3', Photo('jul_sgra_eht.jpg', 1.0, 1.18, (0.5, 0.5), (0.5, 0.5)), 12.05, 15.2),
        ('aug', Photo('aug_perseids1.jpg', 1.0, 1.2, (0.40, 0.45), (0.46, 0.40)), 14.6, 19.3),
        ('aug2', Photo('aug_perseids2.jpg', 1.0, 1.18, (0.62, 0.40), (0.66, 0.34)), 18.8, 25.5),
        ('sep', Photo('sep_harvest_moon_iss.jpg', 1.0, 2.6, (0.46, 0.497), (0.5037, 0.497)), 25.0, 29.9),
        ('sep2', Photo('sep_moonrise_maf.jpg', 1.0, 1.25, (0.38, 0.40), (0.40, 0.34)), 29.4, 35.6),
        ('oct', Photo('oct_orionids.jpg', 1.0, 1.15, (0.5, 0.5), (0.5, 0.45)), 35.1, 38.0),
        ('oct2', Photo('oct_halley_1986.jpg', 1.05, 1.3, (0.32, 0.47), (0.40, 0.47)), 37.4, 40.1),
        ('oct3', orbit_shot, 39.6, 45.2),
        ('nov', shower_nov, 44.7, 55.3),
        ('dec', Photo('dec_geminid_fireball.jpg', 1.0, 1.3, (0.5, 0.42), (0.52, 0.5)), 54.9, 63.9),
    ]
    TILES = ['jul', 'aug', 'sep', 'oct', 'nov', 'dec']
    TILE_U = {'jul': 0.0, 'sep': 0.55, 'nov': 0.85}
    EXTRA = {   # the first part's months, for the outro's grid (as on their own tiles there)
        'jan': (Photo('jan_sun_sdo.jpg', 1.0, 1.28, (0.50, 0.505), (0.50, 0.505), fit=True), 0, 1),
        'feb': (Photo('feb_zodiacal_paranal.jpg', 1.0, 1.18, (0.5, 0.78), (0.5, 0.52)), 0, 1),
        'mar': (Photo('mar_aurora_iss2.jpg', 1.05, 1.25, (0.62, 0.42), (0.55, 0.40)), 0, 1),
        'apr': (Photo('apr_lyrid_iss.jpg', 1.0, 1.9, (0.42, 0.42), (0.386, 0.46)), 0, 1),
        'may': (Photo('may_halley_1986.jpg', 1.05, 1.3, (0.32, 0.47), (0.40, 0.47)), 0, 1),
        'jun': (Photo('jun_nlc_kyiv.jpg', 1.0, 1.15, (0.55, 0.45), (0.6, 0.42)), 0, 1),
    }
    TILE_U.update({'apr': 0.35})
    NO_STREAK = set()
    OUTRO_T0, OUTRO_Z1 = 63.35, 64.55
    OUT_FOCUS, OUT_LIVE = 11, 'dec'
    OUT_TILES = ['jan', 'feb', 'mar', 'apr', 'may', 'jun'] + TILES
    OUT_SHOW = (0, 0)
    OUT_END = 71.3                     # the end card (captions.py END_CARD 71.6)
    OUT_RUN = (67.85, 69.6)
    OUT_LIGHT = (63.75, 66.3)          # «Січень — червень — у першій частині»: the first six light up in turn

SHOT = {n: (p, a, b) for n, p, a, b in SHOTS}
SHOT.update(EXTRA)
MONTH_START = [n for i, (n, p, a, b) in enumerate(SHOTS) if i > 0 and month_of(n) != month_of(SHOTS[i - 1][0])]

# ---------------------------------------------------------------- the grid
GX0, GY0, TW, TH, GAP = 70, 610, 455, 360, 30
# the grid of 6 (2 columns, the hook) and of 12 (3 columns, the outro): (x0, y0, tile w, tile h, gap)
LAYOUT = {2: (70, 610, 455, 360, 30), 3: (70, 600, 297, 232, 24)}
def tile_rect(k, cols=2):
    x0, y0, tw, th, gap = LAYOUT[cols]
    r, c = divmod(k, cols)
    x = x0 + c * (tw + gap); y = y0 + r * (th + gap)
    return (x, y, x + tw, y + th)

_STARS = None
def starfield():
    global _STARS
    if _STARS is None:
        rng = np.random.default_rng(7)
        img = np.zeros((H, W, 3), np.float32)
        n = 2200
        xs, ys = rng.uniform(0, W, n), rng.uniform(0, H, n)
        mag = rng.power(3.0, n)
        b = 0.15 + 0.85 * (1 - mag) ** 6
        for x, y, v in zip(xs, ys, b):
            img[int(y), int(x)] += v * np.array([0.9, 0.95, 1.0])
        img = cv2.GaussianBlur(img, (0, 0), 0.8) * 2.2
        g = np.exp(-((np.arange(H)[:, None] - 900) ** 2 / 9e5 + (np.arange(W)[None] - 700) ** 2 / 4e5))
        img += g[..., None] * np.array([0.05, 0.035, 0.07], np.float32)
        _STARS = np.clip(img + np.array([0.012, 0.014, 0.028], np.float32), 0, 1)
    return _STARS

_TILE_IMG = {}
def tile_source(name):
    # the full-screen picture a tile shows (its shot at the start, or at TILE_U)
    if name not in _TILE_IMG:
        p, a, b = SHOT[name]
        u = TILE_U.get(name, 0.0)
        _TILE_IMG[name] = p(lerp(a, b, u), a, b)[0] if callable(p) else p.render(u)[0]
    return _TILE_IMG[name]

def cover_into(src, rect, extra=1.0):
    # the full-screen picture src cropped (cover) into the rectangle rect -> (patch, x0, y0)
    x0, y0, x1, y1 = rect; w, h = max(2, int(round(x1 - x0))), max(2, int(round(y1 - y0)))
    s = max(w / W, h / H) * extra
    M = np.float32([[s, 0, w / 2 - s * W / 2], [0, s, h / 2 - s * H / 2]])
    patch = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_AREA if s < 0.6 else cv2.INTER_LINEAR)
    return patch, int(round(x0)), int(round(y0))

def round_mask(w, h, r):
    m = np.zeros((h * 2, w * 2), np.uint8)
    cv2.rectangle(m, (2 * r, 0), (2 * w - 2 * r, 2 * h), 255, -1); cv2.rectangle(m, (0, 2 * r), (2 * w, 2 * h - 2 * r), 255, -1)
    for cx, cy in ((2 * r, 2 * r), (2 * w - 2 * r, 2 * r), (2 * r, 2 * h - 2 * r), (2 * w - 2 * r, 2 * h - 2 * r)):
        cv2.circle(m, (cx, cy), 2 * r, 255, -1, lineType=cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def paste(img, patch, x0, y0, alpha):
    h, w = patch.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    p = patch[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; a = alpha[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - a) + p * a

def glow_rect(img, rect, col, a, r=28, width=6):
    # a sun-coloured frame with a soft glow (the roulette's pointer)
    if a <= 0: return
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    lay = np.zeros((H, W), np.float32)
    cv2.rectangle(lay, (x0, y0), (x1, y1), 1.0, width, lineType=cv2.LINE_AA)
    glow = cv2.GaussianBlur(lay, (0, 0), 16) * 3.0
    m = np.clip(lay * 0.95 + glow * 0.5, 0, 1) * a
    c = np.asarray(col, np.float32) / 255
    img[:] = img * (1 - m[..., None]) + c * m[..., None]

_LAB_FONT = {}
def text_patch(s, size, col=(255, 255, 255)):
    k = (s, size, col)
    if k not in _LAB_FONT:
        f = font('Unbounded.ttf', size, 600)
        d0 = ImageDraw.Draw(Image.new('L', (1, 1))); b = d0.textbbox((0, 0), s, font=f)
        w, h = b[2] - b[0] + 40, b[3] - b[1] + 40
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), s, font=f, fill=col + (255,))
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(sh).text((20 - b[0], 22 - b[1]), s, font=f, fill=(0, 0, 0, 230))
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        a = np.asarray(im, np.float32) / 255; sa = np.asarray(sh, np.float32)[..., 3] / 255
        _LAB_FONT[k] = (a[..., :3], a[..., 3], sa)
    return _LAB_FONT[k]

def draw_label(img, s, x, y, size, alpha, col=(255, 255, 255)):
    rgb, a, sa = text_patch(s, size, col)
    h, w = a.shape
    x0, y0 = int(x) - 20, int(y) - h + 20
    paste(img, np.zeros_like(rgb), x0, y0, sa * 0.85 * alpha)
    paste(img, rgb, x0, y0, a * alpha)

def grid(t, names, labels, focus=None, zoom=0.0, live=None, hi=None, appear=None, dim_all=1.0, cols=2):
    # names: the shot each tile shows (None: an empty, 'coming soon' tile); focus: the tile the camera dives into,
    # zoom 0..1; live: the full-screen picture the focus tile grows into; hi: (tile, strength) of the highlight
    img = starfield().copy()
    n = len(names)
    rects = [tile_rect(k, cols) for k in range(n)]
    # the camera: scales the grid about the focus tile's centre as it grows
    if focus is not None and zoom > 0:
        fx = (rects[focus][0] + rects[focus][2]) / 2; fy = (rects[focus][1] + rects[focus][3]) / 2
        cz = 1 + 1.6 * zoom
        def cam(r): return (W / 2 + (r[0] - fx) * cz, H / 2 + (r[1] - fy) * cz, W / 2 + (r[2] - fx) * cz, H / 2 + (r[3] - fy) * cz)
    else:
        def cam(r): return r
    order = [k for k in range(n) if k != focus] + ([focus] if focus is not None else [])
    for k in order:
        r = cam(rects[k])
        if k == focus and zoom > 0:
            r = tuple(lerp(r[j], (0, 0, W, H)[j], ease(zoom)) for j in range(4))
        ap = 1.0 if appear is None else appear(k)
        if ap <= 0: continue
        if k != focus: ap *= 1 - sm(zoom * 1.6)
        if ap <= 0: continue
        # each tile pops in: a little scale from its centre
        sc = 0.86 + 0.14 * ease(ap) if appear is not None else 1.0
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        r = (cx + (r[0] - cx) * sc, cy + (r[1] - cy) * sc, cx + (r[2] - cx) * sc, cy + (r[3] - cy) * sc)
        hk = (hi.get(k, 0.0) if isinstance(hi, dict) else (hi[1] if hi and hi[0] == k else 0.0))
        if hk > 0:   # the highlighted tile grows a little
            g = 1 + 0.045 * hk
            r = (cx + (r[0] - cx) * g, cy + (r[1] - cy) * g, cx + (r[2] - cx) * g, cy + (r[3] - cy) * g)
        nm = names[k]
        src = live if (k == focus and live is not None) else (tile_source(nm) if nm else None)
        w, h = int(round(r[2] - r[0])), int(round(r[3] - r[1]))
        if w < 4 or h < 4: continue
        if src is not None:
            patch, x0, y0 = cover_into(src, r, extra=1.0 + 0.03 * math.sin(t * 0.7 + k))
        else:
            patch, x0, y0 = cover_into(starfield(), r, extra=1.6 + 0.2 * k)
            patch = patch * 0.8 + np.array([0.03, 0.035, 0.07], np.float32)
            qa = text_patch('?', max(12, int(96 * w / 297)), (200, 210, 235))
            qh, qw = qa[1].shape
            ox, oy = max(0, (w - qw) // 2), max(0, (h - qh) // 2 - int(h * 0.08))
            if qw < w and qh < h:
                sub = patch[oy:oy + qh, ox:ox + qw]
                a_ = qa[1][..., None] * 0.55
                patch[oy:oy + qh, ox:ox + qw] = sub * (1 - a_) + qa[0] * a_
        # tiles not under the pointer are dimmed while the roulette runs
        bright = dim_all if hi is None else lerp(0.55, 1.0, hk) * dim_all
        if k == focus and zoom > 0: bright = lerp(bright, 1.0, sm(zoom * 2))
        if bright != 1.0: patch = patch * bright
        rad = int(lerp(26, 0, sm(zoom * 1.3))) if k == focus else 26
        m = round_mask(patch.shape[1], patch.shape[0], max(1, rad)) * ap if rad > 0 else np.full(patch.shape[:2], ap, np.float32)
        # a soft dark foot for the month's name
        hh = patch.shape[0]; foot = np.clip((np.arange(hh) / hh - 0.55) / 0.45, 0, 1)[:, None, None] ** 1.5
        lab_a = (1 - sm(zoom * 2.2)) if k == focus else 1.0
        patch = patch * (1 - 0.55 * foot * lab_a)
        paste(img, patch, x0, y0, m)
        if hk > 0: glow_rect(img, r, SUN, hk * ap * (1 - sm(zoom * 2)))
        if lab_a * ap > 0.01:
            tw0, th0 = LAYOUT[cols][2], LAYOUT[cols][3]
            fs = int((36 if cols == 2 else 28) * (r[2] - r[0]) / tw0)
            if 8 < fs < 200:
                draw_label(img, labels[k], r[0] + (22 if cols == 2 else 16) * (r[2] - r[0]) / tw0, r[3] - (18 if cols == 2 else 12) * (r[3] - r[1]) / th0, fs,
                           lab_a * ap, SUN if hk > 0.5 else (255, 255, 255))
    return img

# ---------------------------------------------------------------- a meteor shower (artist's view, real stars)
# The real sky (stars.6.json, d3-celestial) around a radiant, gnomonic projection; meteors fly out of the radiant,
# a dark mountain ridge and a little dawn glow at the bottom. Rate rises to a short peak.
_SKY = None
def sky_stars():
    global _SKY
    if _SKY is None:
        d = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))
        ra = np.array([f['geometry']['coordinates'][0] for f in d['features']]); de = np.array([f['geometry']['coordinates'][1] for f in d['features']])
        mag = np.array([f['properties']['mag'] for f in d['features']])
        bv = np.array([float(f['properties'].get('bv') or 0.6) for f in d['features']])
        _SKY = (radec_vec(ra, de), mag, bv)
    return _SKY

def radec_vec(ra, de):
    ra, de = np.radians(ra), np.radians(de)
    return np.stack([np.cos(de) * np.cos(ra), np.cos(de) * np.sin(ra), np.sin(de)], -1)

def cam_basis(ra, de, roll=0.0):
    f = radec_vec(np.array(ra), np.array(de)).reshape(3)
    up0 = np.array([0, 0, 1.0]); r = np.cross(f, up0); r /= np.linalg.norm(r); u = np.cross(r, f)
    c, s_ = math.cos(roll), math.sin(roll)
    return f, r * c + u * s_, u * c - r * s_

def proj(V, basis, fov_v):
    f, r, u = basis; z = V @ f
    k = (H / 2) / math.tan(math.radians(fov_v) / 2)
    with np.errstate(divide='ignore', invalid='ignore'):
        x = W / 2 + k * (V @ r) / z; y = H / 2 - k * (V @ u) / z
    return x, y, z

def bv_rgb(bv):
    t = np.clip((bv + 0.2) / 1.8, 0, 1)[:, None]
    return np.array([0.75, 0.85, 1.0]) * (1 - t) + np.array([1.0, 0.82, 0.6]) * t

_RIDGE = None
def ridge():
    global _RIDGE
    if _RIDGE is None:
        rng = np.random.default_rng(3); x = np.arange(W)
        y = 1700 + sum(a * np.sin(x / l + rng.uniform(0, 6)) for a, l in ((60, 190), (28, 70), (12, 23), (5, 7)))
        y -= 120 * np.exp(-((x - 760) / 220.0) ** 2)
        _RIDGE = y
    return _RIDGE

def make_meteors(seed, t0, t1, n, peak, width, rad, spread=38):
    rng = np.random.default_rng(seed); mets = []
    while len(mets) < n:
        t = rng.uniform(t0, t1)
        if rng.uniform() > 0.25 + 0.75 * math.exp(-((t - peak) / width) ** 2): continue
        ang = rng.uniform(0, 2 * math.pi); off = rng.uniform(4, spread); ln = rng.uniform(6, 18)
        mets.append((t, rng.uniform(0.45, 0.9), ang, off, ln, rng.uniform(0.5, 1.0) ** 1.5, rng.uniform()))
    return mets

def gc_point(a, b, ang):
    # the point ang degrees from a along the great circle towards b
    b = b - a * (a @ b); b /= np.linalg.norm(b); g = math.radians(ang)
    return a * math.cos(g) + b * math.sin(g)

def shot_shower(t, t0, t1, rad_radec, cen, fov, mets, roll=0.0, drift=(0, 0), soft=False):
    u = (t - t0) / (t1 - t0)
    basis = cam_basis(cen[0] + drift[0] * u, cen[1] + drift[1] * u, roll)
    img = np.zeros((H, W, 3), np.float32)
    V, mag, bv = sky_stars()
    x, y, z = proj(V, basis, fov)
    ok = (z > 0.2) & (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5)
    br = np.clip(10 ** (-0.4 * (mag[ok] - 3.2)), 0.10, 3.0) * 0.8
    col = bv_rgb(bv[ok])
    lay = np.zeros((H, W, 3), np.float32)
    for xi, yi, b, c in zip(x[ok], y[ok], br, col):
        r = 1.0 + 1.5 * min(1.5, b) ** 0.5
        cv2.circle(lay, (int(xi * 4), int(yi * 4)), int(r * 4), tuple(float(v) for v in c * min(b, 1.6)), -1, cv2.LINE_AA, 2)
    img += cv2.GaussianBlur(lay, (0, 0), 0.7) + cv2.GaussianBlur(lay, (0, 0), 5) * 0.25
    # faint Milky-Way-free sky: a deep blue, lighter towards the dawn at the bottom
    yy = np.arange(H, dtype=np.float32)[:, None, None] / H
    img += np.array([0.010, 0.016, 0.040], np.float32) + np.array([0.03, 0.07, 0.15], np.float32) * np.clip((yy - 0.5) / 0.5, 0, 1) ** 2.0
    # the meteors
    R = radec_vec(np.array(rad_radec[0]), np.array(rad_radec[1])).reshape(3)
    ml = np.zeros((H, W, 3), np.float32)
    for (ts, dur, ang, off, ln, b, hue) in mets:
        k = (t - ts) / dur
        if not 0 <= k <= 1.35: continue
        far = gc_point(R, R + np.array([math.cos(ang), math.sin(ang), 0.3 * math.cos(3 * ang)]), 90)
        head = gc_point(R, far, off + ln * min(k, 1.0)); tail = gc_point(R, far, off + ln * max(0.0, min(k, 1.0) - 0.55))
        hx, hy, hz = proj(head[None], basis, fov); tx, ty, tz = proj(tail[None], basis, fov)
        if hz[0] <= 0 or tz[0] <= 0: continue
        fade = (math.sin(math.pi * min(k, 1.0)) ** 0.7 if k <= 1 else 0.0)
        c = np.array([0.85, 1.0, 0.9]) if hue < 0.3 else np.array([1.0, 0.95, 0.85])
        steps = 14
        for j in range(steps):
            a0, a1 = j / steps, (j + 1) / steps
            p0 = (tx[0] + (hx[0] - tx[0]) * a0, ty[0] + (hy[0] - ty[0]) * a0); p1 = (tx[0] + (hx[0] - tx[0]) * a1, ty[0] + (hy[0] - ty[0]) * a1)
            v = b * fade * a1 ** 1.6 * 1.4
            cv2.line(ml, (int(p0[0] * 4), int(p0[1] * 4)), (int(p1[0] * 4), int(p1[1] * 4)), tuple(float(q) for q in c * v), 3 * 4 // 2, cv2.LINE_AA, 2)
        if k > 1:   # the train glows on a moment after the head's gone
            g = b * 0.25 * max(0.0, 1 - (k - 1) / 0.35)
            cv2.line(ml, (int(tx[0] * 4), int(ty[0] * 4)), (int(hx[0] * 4), int(hy[0] * 4)), tuple(float(q) for q in np.array([0.5, 0.9, 0.7]) * g), 4, cv2.LINE_AA, 2)
    mm = cv2.GaussianBlur(ml, (0, 0), 1.0) + cv2.GaussianBlur(ml, (0, 0), 9) * 0.6
    if soft: mm = mm / (1 + 0.8 * mm)
    img += mm
    # the ridge (a dark mountain line)
    ry = ridge()
    m = (np.arange(H)[:, None] > ry[None, :]).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    img = img * (1 - m) + np.array([0.006, 0.008, 0.014], np.float32) * m
    return np.clip(img, 0, 1)

# ---- November: the Leonids, then the storm of 17 Nov 1966 (artist's view): radiant in Leo (RA 152°, Dec +22°)
def make_mets(seed, n, t0, t1, density, dur=(0.25, 0.5), off=(3, 40), ln=(5, 16), bright=(0.45, 1.0)):
    # density(t): relative rate 0..1 (rejection sampling)
    rng = np.random.default_rng(seed); out = []
    while len(out) < n:
        t = rng.uniform(t0, t1)
        if rng.uniform() > density(t): continue
        out.append((t, rng.uniform(*dur), rng.uniform(0, 2 * math.pi), rng.uniform(*off), rng.uniform(*ln),
                    rng.uniform(*bright) ** 1.5, rng.uniform()))
    return out

STORM_T = (50.6, 54.9)       # «справжня зоряна буря» … «сорок метеорів щосекунди»
LEO = make_mets(21, 24, 44.6, 55.3, lambda t: 1.0, dur=(0.3, 0.55)) + \
      make_mets(22, 1700, STORM_T[0] - 0.4, 55.3, lambda t: min(1.0, max(0.0, (t - STORM_T[0] + 0.4) / (STORM_T[1] - STORM_T[0])) ** 1.2),
                dur=(0.28, 0.6), off=(2, 44), ln=(4, 20), bright=(0.4, 1.0))
def shot_storm(t, a, b):
    return shot_shower(t, a, b, (152.0, 22.0), (150.0, 8.0), 84.0, LEO, roll=-0.1, drift=(-3, 2), soft=True), {}

# ---- October: the Earth crosses the dust of Halley's comet twice a year (a schematic, not to scale)
ORB_SUN = (540.0, 1010.0); ORB_R = 300.0
ORB_E = 0.9; ORB_Q = 0.649 * ORB_R; ORB_P = ORB_Q * (1 + ORB_E)    # crossings at ν = ±75° from the perihelion
ORB_X = math.radians(75.0)
def orb_pt(nu):
    r = ORB_P / (1 + ORB_E * np.cos(nu))
    return ORB_SUN[0] + r * np.sin(nu), ORB_SUN[1] + r * np.cos(nu)
def earth_ang(t):
    # one loop (a year) every 2.4 s; the May crossing (+75°) at 43.15 s, October (−75°) a second later
    return ORB_X - (t - 43.15) * math.radians(150.0)
_DUST = None
def dust():
    global _DUST
    if _DUST is None:
        rng = np.random.default_rng(5); n = 9000
        nu = rng.uniform(-2.75, 2.75, n); off = rng.normal(0, 1, n) * (6 + 10 * np.abs(np.sin(nu / 2)))
        _DUST = (nu, off, rng.uniform(0.3, 1.0, n), rng.uniform(0, 1, n))
    return _DUST

def shot_orbit(t, a, b):
    img = starfield().copy() * 0.8
    lay = np.zeros((H, W, 3), np.float32)
    k = 4
    # the Earth's orbit
    cv2.circle(lay, (int(ORB_SUN[0] * k), int(ORB_SUN[1] * k)), int(ORB_R * k), (0.25, 0.45, 0.85), 2 * k // 2 + 2, cv2.LINE_AA, 2)
    # the comet's orbit (thin) and its dust along it (drifting slowly)
    nu_l = np.linspace(-2.75, 2.75, 600); x, y = orb_pt(nu_l)
    pts = np.stack([x * k, y * k], -1).astype(np.int32)
    cv2.polylines(lay, [pts], False, (0.55, 0.45, 0.30), 4, cv2.LINE_AA, 2)
    nu, off, br, ph = dust()
    nu2 = ((nu + 0.06 * t + 2.75) % 5.5) - 2.75
    x, y = orb_pt(nu2)
    # spread across the orbit (along the normal)
    dx, dy = np.gradient(x), np.gradient(y)
    nx = np.cos(nu2); ny = -np.sin(nu2)
    x = x + nx * off; y = y + ny * off
    ok = (x > 0) & (x < W) & (y > 0) & (y < H)
    tw = 0.7 + 0.3 * np.sin(t * 3 + ph * 30)
    np.add.at(lay, (y[ok].astype(int), x[ok].astype(int)), (np.array([1.0, 0.85, 0.6])[None] * (br * tw)[ok, None] * 0.55))
    img += cv2.GaussianBlur(lay, (0, 0), 0.9) * 1.4 + cv2.GaussianBlur(lay, (0, 0), 6) * 0.8
    # the Sun
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d2 = (xx - ORB_SUN[0]) ** 2 + (yy - ORB_SUN[1]) ** 2
    img += (np.exp(-d2 / (2 * 22 ** 2)) * 1.6 + np.exp(-d2 / (2 * 90 ** 2)) * 0.35)[..., None] * np.array([1.0, 0.78, 0.45], np.float32)
    # the Earth, and a burst of meteors when it's in the dust
    ea = earth_ang(t)
    ex, ey = ORB_SUN[0] + ORB_R * math.sin(ea), ORB_SUN[1] + ORB_R * math.cos(ea)
    el = np.zeros((H, W, 3), np.float32)
    cv2.circle(el, (int(ex * k), int(ey * k)), 13 * k, (0.35, 0.65, 1.0), -1, cv2.LINE_AA, 2)
    img += cv2.GaussianBlur(el, (0, 0), 1.2) + cv2.GaussianBlur(el, (0, 0), 14) * 0.9
    for xa in (ORB_X, -ORB_X):
        dd = math.atan2(math.sin(ea - xa), math.cos(ea - xa))
        g = math.exp(-(dd / math.radians(14)) ** 2)
        if g > 0.02:
            px, py = ORB_SUN[0] + ORB_R * math.sin(xa), ORB_SUN[1] + ORB_R * math.cos(xa)
            d2c = (xx - px) ** 2 + (yy - py) ** 2
            img += (np.exp(-d2c / (2 * 40 ** 2)) * 0.9 * g)[..., None] * np.array([1.0, 0.85, 0.55], np.float32)
    may = orb_pt(ORB_X); octo = orb_pt(-ORB_X)
    lab = {'sun': list(ORB_SUN), 'earth': [ex, ey], 'may': [float(may[0]), float(may[1])], 'oct': [float(octo[0]), float(octo[1])],
           'trail': [float(orb_pt(1.55)[0]) - 30, float(orb_pt(1.55)[1]) - 20]}
    return np.clip(img, 0, 1), lab

# ---------------------------------------------------------------- shots
QUA = make_meteors(11, 11.4, 17.8, 46, 15.2, 1.8, None)
def shot_photo(name, t):
    p, a, b = SHOT[name]
    if callable(p):
        y, lab = p(t, a, b); lab = dict(lab, shot=name)
        return y * SHADE, lab
    u = (t - a) / (b - a)
    u = 0.75 * u + 0.25 * sm(u)          # nearly constant speed, soft ends
    y, geo = p.render(u)
    lab = {'shot': name}
    if name == 'apr':
        x, yy = p.to_screen(u, *LYRID); lab['lyrid'] = [round(x, 1), round(yy, 1)]
    return y * SHADE, lab

# the roulette: the pointer steps over the tiles slower and slower and lands on the first one
def roulette(t):
    if t < R_T0: return None
    i = 0
    while i < R_STEPS and t >= R_T0 + (R_T1 - R_T0) * ((i + 1) / R_STEPS) ** 1.7: i += 1
    k = (i + 1) % 6 if i < R_STEPS else 0
    ti = R_T0 + (R_T1 - R_T0) * (i / R_STEPS) ** 1.7 if i else R_T0
    return k, (1.0 if i >= R_STEPS else 0.55 + 0.45 * math.exp(-(t - ti) * 6)), i >= R_STEPS

def shot_hook(t):
    first = TILES[0]
    live = shot_photo(first, t)[0] if t > HOOK_Z0 - 0.05 else None
    z = (t - HOOK_Z0) / (HOOK_Z1 - HOOK_Z0)
    r = roulette(t)
    if r is None: hi = None
    else:
        k, s, done = r
        pulse = 1.0 if not done else 1.0
        hi = (k, s * pulse)
    labels = MONTHS
    img = grid(t, TILES, labels, focus=0, zoom=max(0.0, min(1.0, z)), live=live, hi=hi)
    for d in (0.0, 0.18):
        u = (t - R_T1 - d) / 0.85
        if 0 <= u <= 1 and z <= 0:
            r = tile_rect(0); e = 10 + 150 * ease(u)
            glow_rect(img, (r[0] - e, r[1] - e, r[2] + e, r[3] + e), SUN, 0.75 * (1 - u) ** 2, width=4)
    return img, {'shot': 'hook'}

def shot_outro(t):
    z = 1 - ease((t - OUTRO_T0) / (OUTRO_Z1 - OUTRO_T0))
    p, a, b = SHOT[OUT_LIVE]
    live = shot_photo(OUT_LIVE, min(t, b - 0.01))[0] if z > 0 else None
    other = [k for k, n in enumerate(OUT_TILES) if n is None]
    gone = 1 - sm((t - OUT_END) / 0.8)      # the tiles melt away before the end card
    def appear(k):
        if k not in other: return gone
        return sm((t - OUT_SHOW[0] - other.index(k) * OUT_SHOW[1]) / 0.35) * gone
    hi = None
    if OUT_LIGHT and OUT_LIGHT[0] - 0.3 <= t < OUT_LIGHT[1] + 0.4:
        hi = {k: sm((t - OUT_LIGHT[0] - k * 0.22) / 0.3) * (1 - sm((t - OUT_LIGHT[1]) / 0.4)) for k in range(6)}
    if OUT_RUN[0] <= t < OUT_RUN[1]:
        hi = (int((t - OUT_RUN[0]) * 8.5) % 12, 1.0)
    img = grid(t, OUT_TILES, MONTHS1 + MONTHS2, focus=OUT_FOCUS, zoom=z, live=live, hi=hi, appear=appear, cols=3)
    return img, {'shot': 'outro'}

# ---------------------------------------------------------------- effects
def zoom_img(img, z, blur=0.0, n=6):
    # scale about the centre (z >= 1: no empty edges); blur: a radial zoom blur (the copies spread over z..z*(1+blur))
    zs = [z * (1 + blur * j / max(1, n - 1)) for j in range(n)] if blur > 0.002 else [z]
    acc = None
    for q in zs:
        M = np.float32([[q, 0, W / 2 * (1 - q)], [0, q, H / 2 * (1 - q)]])
        w = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        acc = w if acc is None else acc + w
    return acc / len(zs)

def streak(img, t, t0, dur, p0, p1, bright=1.0, col=(1.0, 0.82, 0.52)):
    # a meteor across the screen: a bright head, a tapering trail, a soft glow (added, never a full-frame flash)
    k = (t - t0) / dur
    if not 0 <= k <= 1.3: return img
    hx, hy = lerp(p0[0], p1[0], min(k, 1.0)), lerp(p0[1], p1[1], min(k, 1.0))
    tl = 0.45
    tx, ty = lerp(p0[0], p1[0], max(0.0, min(k, 1.0) - tl)), lerp(p0[1], p1[1], max(0.0, min(k, 1.0) - tl))
    fade = math.sin(math.pi * min(k, 1.0)) ** 0.6 if k <= 1 else 0.0
    if fade <= 0: return img
    lay = np.zeros((H, W, 3), np.float32); c = np.asarray(col, np.float32)
    n = 24
    for j in range(n):
        a0, a1 = j / n, (j + 1) / n
        v = bright * fade * a1 ** 2.0
        q0 = (int((tx + (hx - tx) * a0) * 4), int((ty + (hy - ty) * a0) * 4)); q1 = (int((tx + (hx - tx) * a1) * 4), int((ty + (hy - ty) * a1) * 4))
        cv2.line(lay, q0, q1, tuple(float(x) for x in c * v), int(4 * (1 + 3 * a1)), cv2.LINE_AA, 2)
    cv2.circle(lay, (int(hx * 4), int(hy * 4)), 4 * 5, tuple(float(x) for x in c * bright * fade), -1, cv2.LINE_AA, 2)
    glow = cv2.GaussianBlur(lay, (0, 0), 14) * 1.2 + cv2.GaussianBlur(lay, (0, 0), 40) * 0.8
    return img + cv2.GaussianBlur(lay, (0, 0), 1.0) + glow

# the meteor's path for each change of month: (from, to) on screen, alternating directions
_MET_PATHS = [((1180, 120), (-120, 1500)), ((-100, 260), (1180, 1350)), ((1150, 700), (-150, 1650))]

def frame(t):
    if t >= OUTRO_T0:
        y, lab = shot_outro(t); return np.clip(y, 0, 1), lab
    act = [('hook', 0.0, HOOK_Z1 + 0.01)] if t < HOOK_Z1 + 0.01 else []
    act += [(n, a, b) for n, p, a, b in SHOTS if a <= t < b and t >= HOOK_Z1 + 0.01]
    if not act: act = [(SHOTS[-1][0], SHOTS[-1][2], SHOTS[-1][3])]
    out = None; lab = {}
    for n, a, b in act:
        y, l = shot_hook(t) if n == 'hook' else shot_photo(n, t)
        if out is None: out, lab = y, l; continue
        prev = [(nn, aa, bb) for nn, aa, bb in act if nn != n]
        prev_end = min(bb for nn, aa, bb in prev)
        k = sm((t - a) / max(1e-3, prev_end - a))
        if n != 'hook' and prev[0][0] != 'hook' and (month_of(prev[0][0]) != month_of(n) or n in ZOOM_ALSO):
            # a new month: the camera flies through — the old shot rushes on, the new one settles in, a zoom blur
            # at the crossing; a meteor crosses the screen
            out = zoom_img(out, 1 + 0.16 * k ** 1.5, 0.05 * math.sin(math.pi * k))
            y = zoom_img(y, 1 + 0.12 * (1 - k) ** 1.5, 0.05 * math.sin(math.pi * k))
        out = out * (1 - k) + y * k
        if k > 0.5: lab = l
    # the meteors of the month changes
    for j, (n, p, a, b) in enumerate([sh for sh in SHOTS if sh[0] in MONTH_START] if STREAKS else []):
        if n in NO_STREAK: continue
        pa, pb = _MET_PATHS[j % len(_MET_PATHS)]
        prev_end = max(bb for nn, pp, aa, bb in SHOTS if aa < a)
        out = streak(out, t, a - 0.15, (prev_end - a) + 0.55, pa, pb, bright=0.85)
    return np.clip(out, 0, 1), lab

def save(i):
    t = i / FPS
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p) and os.path.exists(os.path.join(OUT, f'l_{i:05d}.json')): return
    y, lab = frame(t)
    Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(p, quality=93)
    json.dump(lab, open(os.path.join(OUT, f'l_{i:05d}.json'), 'w'))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[2:]
    if args and args[0] == 'still':
        for a in args[1:]:
            t = float(a); y, lab = frame(t)
            Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(os.path.join(WORK, f'still_{t:06.2f}.jpg'), quality=92)
            print(t, lab, flush=True)
        sys.exit()
    nw = int(args[0]) if args else 3
    frames = [int(a) for a in args[1:]] or list(range(int(DUR * FPS)))
    with Pool(nw) as p:
        for k, _ in enumerate(p.imap_unordered(save, frames, chunksize=4)):
            if k % 100 == 0: print(k, '/', len(frames), flush=True)
    labs = {}
    for i in range(int(DUR * FPS)):
        q = os.path.join(OUT, f'l_{i:05d}.json')
        if os.path.exists(q): labs[str(i)] = json.load(open(q))
    json.dump(labs, open(os.path.join(WORK, 'labels.json'), 'w'))
    print('done')
