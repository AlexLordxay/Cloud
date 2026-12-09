# «Перша зоря Святвечора» — every frame of the video (before the captions): the shots over the rendered plates
# (land.py) with the camera turning and closing in, the sky darkening minute by minute, soft dissolves between shots.
#   python3 frames.py [workers] [from_s] [to_s]   -> work/christmas/frames/f_%05d.jpg, work/christmas/labels.json
# Frames already on disk are kept (REDO=1 to draw them again).
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import comp, illus

TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'christmas'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 83.0, 1080, 1920

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, x): return a + (b - a) * x
def hm(h, m): return h * 60 + m

# ---------------------------------------------------------------- the shots
# each: (name, start, end); neighbours overlap = a dissolve over the overlap
SHOTS = [
    ('open', 0.0, 8.4),       # the village at dusk, the Moon just up over the forest        «Цього Святвечора…»
    ('win1', 7.6, 13.6),      # the child at the frosty window, the candle                  «За давнім звичаєм…»
    ('bands', 12.8, 26.8),    # closing in on the east: the Earth's shadow, the Belt of Venus
    ('first', 26.0, 32.2),    # Capella lights up; the camera rises to it and dives in       «І ось вона…»
    ('capella', 31.6, 41.4),  # the four stars (illustration)
    ('ray', 40.8, 45.4),      # its light comes down to the window: 43 years
    ('win2', 44.8, 51.4),     # the child again, closer                                      «…коли наші батьки…»
    ('moon', 50.8, 64.4),     # the full Moon over the church (long lens)                    «…зійде повня…»
    ('magi', 63.8, 74.4),     # the sky deepens: what did the Magi see? (illustration)
    ('carol', 73.8, 77.0),    # the carolers with the star and the вертеп
    ('final', 76.4, DUR),     # the village at night; the question; the end card
]

def shot(name, t):
    a, b = [(s[1], s[2]) for s in SHOTS if s[0] == name][0]
    u = (t - a) / (b - a)
    if name == 'open':
        k = ease(u)
        return comp.frame('village', t, hm(16, 34) + 3 * u, view=dict(zoom=1.0 + 0.07 * k, dpitch=0.4 * k), mlim=-2.0)
    if name == 'win1':
        return comp.frame('window', t, hm(16, 37), view=dict(zoom=1.07 + 0.06 * ease(u), dpitch=-2.0), close=True, mlim=-2.0)
    if name == 'bands':
        k = ease(u)
        return comp.frame('village', t, hm(16, 37) + 4 * u, view=dict(zoom=1.0 + 0.30 * k, dpitch=3.0 * k, daz=-3.0 * k), mlim=-2.0)
    if name == 'first':
        # from where 'bands' ended up, rise till Capella stands in the upper middle with a strip of the village below,
        # then dive into it (the view's middle slides onto the star as the zoom grows)
        k = ease((t - 26.0) / 2.9)
        dive = sm((t - 30.9) / 1.3) ** 1.6
        caz, calt = capella_altaz(hm(16, 41) + 3 * u)
        # (sideways only as far as the plate reaches while the village is in view; centred on the star in the dive)
        daz = lerp(-3.0, -3.6, k) + (caz - 62.0 + 3.6) * sm((t - 30.6) / 1.2)
        dp = lerp(3.0, calt - 13.0, k) + 9.0 * sm((t - 30.6) / 1.2)
        zoom = lerp(1.30, 1.40, k) * (1 + 3.2 * dive)
        ml = lerp(-2.0, 0.35, sm((t - 26.5) / 1.6)) + 1.2 * sm((t - 28.6) / 2.5)
        glow = sm((t - 26.6) / 1.2) * (1 + 3.0 * dive)
        return comp.frame('village', t, hm(16, 41) + 3 * u, view=dict(zoom=zoom, dpitch=dp, daz=daz), mlim=ml, cap_glow=glow)
    if name == 'capella':
        img, lab = illus.capella(t, u)
        return comp.tone(img, 1.45), lab
    if name == 'ray':
        k = ease(u)
        return comp.frame('village', t, hm(16, 46), view=dict(zoom=1.0 + 0.04 * k, dpitch=1.5), mlim=1.6, cap_glow=0.7)
    if name == 'win2':
        return comp.frame('window', t, hm(16, 47), view=dict(zoom=1.14 + 0.10 * ease(u), dpitch=-2.0 - 0.8 * ease(u), daz=0.9 * ease(u)), close=True)
    if name == 'moon':
        return comp.frame('moonrise', t, hm(16, 50) + 5.5 * u, view=dict(zoom=1.0 + 0.04 * ease(u), dpitch=0.5), moon_ext=True)
    if name == 'magi':
        k = ease(u)
        return comp.frame('village', t, hm(17, 4) + 2 * u, view=dict(zoom=1.10 + 0.04 * k, dpitch=lerp(9.0, 12.0, k)))
    if name == 'carol':
        return comp.frame('carol2', t, hm(17, 6), view=dict(zoom=1.0 + 0.06 * ease(u)), moon_ext=True)
    if name == 'final':
        k = ease(min(1.0, u * 1.6))
        return comp.frame('village', t, hm(17, 7) + 2 * u, view=dict(zoom=1.08 - 0.08 * k, dpitch=1.0 - 1.0 * k))
    raise ValueError(name)

_CAP = {}
def capella_altaz(minute):
    key = round(minute, 2)
    if key not in _CAP:
        ra, de, mag, bv = comp.catalog(); j = int(np.argmin((ra - 79.17) ** 2 + (de - 45.998) ** 2))
        az, alt, _, _ = comp.star_altaz(comp.utc_of(minute)); _CAP[key] = (float(az[j]), float(alt[j]))
    return _CAP[key]

# ---------------------------------------------------------------- drawn on top (screen blend, display space)
def screen_add(out, lay, k=2.5):
    return 1 - (1 - out) * np.exp(-lay * k)

def light_ray(out, lab, t):
    """Capella's light coming down to the child's window: a faint golden beam that grows from the star (brightest at
    the star, so it doesn't read as a falling meteor), sparks of light running down it, the window answering with a
    soft flare as it arrives (41.5 -> 44.5 s)"""
    c, w = lab.get('capella'), lab.get('win0')
    if not c or not w: return out
    p = sm((t - 41.5) / 3.0); fade = 1 - sm((t - 44.9) / 0.5)
    if p <= 0 or fade <= 0: return out
    x0, y0 = c; x1, y1 = w
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    s_ = (xx - x0) * ux + (yy - y0) * uy                     # along the beam (px)
    d_ = np.abs(-(xx - x0) * uy + (yy - y0) * ux)            # across it
    head = p * L
    along = np.clip(1 - s_ / max(head, 1.0), 0, 1) ** 0.7 * (s_ > 0) * comp.sm((head - s_) / 40.0)
    lay = along * (np.exp(-d_ / 1.4) * 0.16 + np.exp(-d_ / 9.0) * 0.05)
    # sparks running down the beam behind the front, one after another
    for k in range(7):
        sk = (t * 260 + k * L / 7) % max(head, 1.0)
        bx, by = x0 + ux * sk, y0 + uy * sk
        lay += np.exp(-((xx - bx) ** 2 + (yy - by) ** 2) / (2 * 3.2 ** 2)) * 0.35 * (1 - sk / max(head, 1.0))
    arr = sm((t - 44.2) / 0.35) * (1 - sm((t - 44.7) / 0.6))
    if arr > 0: lay += np.exp(-((xx - x1) ** 2 + (yy - y1) ** 2) / (2 * 26.0 ** 2)) * 0.55 * arr
    col = np.array([1.0, 0.84, 0.58], np.float32)
    return screen_add(out, lay[..., None] * col * fade)

def magi_overlay(out, t, lab):
    u = (t - 68.6) / 5.3
    if u <= 0 or t > 74.6: return out, {}
    lay = np.zeros((H, W, 3), np.float32)
    lb = illus.bethlehem(lay, t, min(1.0, u), W, H, cx=640, cy=640)
    fade = 1 - sm((t - 73.9) / 0.6)
    return screen_add(out, lay * fade, 3.0), lb

# ---------------------------------------------------------------- one frame
def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2] or (s[0] == 'final' and t >= s[1])]
    outs = []
    for name, a, b in act:
        img, lab = shot(name, t)
        img = np.asarray(img, np.float32)
        if name == 'ray': img = light_ray(img, lab, t)
        if name == 'magi':
            img, lb = magi_overlay(img, t, lab); lab = dict(lab, **lb)
        outs.append((name, a, b, img, lab))
    if len(outs) == 1:
        img = outs[0][3]; lab = dict(outs[0][4], shot=outs[0][0])
    else:
        (n0, a0, b0, i0, l0), (n1, a1, b1, i1, l1) = outs[0], outs[1]
        w = sm((t - a1) / (b0 - a1))
        img = i0 * (1 - w) + i1 * w
        lab = dict(l1 if w > 0.5 else l0, shot=n1 if w > 0.5 else n0, mix=w)
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    im.save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, clean(lab)

def clean(d):
    out = {}
    for k, v in d.items():
        if v is None: continue
        if isinstance(v, (tuple, list, np.ndarray)): out[k] = [float(x) for x in np.ravel(v)]
        elif isinstance(v, (int, float, np.floating, np.integer)): out[k] = float(v)
        else: out[k] = v
    return out

def init():
    cv2.setNumThreads(1)

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    redo = os.environ.get('REDO') == '1'
    todo = [i for i in range(int(round(t0 * FPS)), int(round(t1 * FPS)))
            if redo or not os.path.exists(os.path.join(FR, f'f_{i:05d}.jpg')) or str(i) not in labels]
    print(len(todo), 'frames to draw', flush=True)
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 60 == 0:
                print(n, '/', len(todo), flush=True)
                json.dump(labels, open(lp, 'w'))
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))
