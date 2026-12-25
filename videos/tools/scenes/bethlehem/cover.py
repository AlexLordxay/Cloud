# «Віфлеємська зоря: що бачили волхви?» — the cover: the hook's view (Bethlehem on the ridge, the shepherds' fire, Venus and
# Jupiter merged in one star, 17 June 2 BC), rendered brighter for a small thumbnail.  -> videos/bethlehem_cover.jpg
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
sys.argv = ['x']; sys.path.insert(0, HERE)
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import render as R
W, H = R.W, R.H
tt = R.t_2bc(46.0); P = R.view(277.0, 15.6, 44.0)
out, lab = R.frame_sky_land(3.0, tt, P, mlim=5.0, planets=False, moon=False, lamp=1.7, expo=15.0)
a = out.astype(np.float32)
sky = np.clip(1 - R.land_layers(P, R.K.pixel_dirs(P, W, H))['A'], 0, 1)[..., None].astype(np.float32)
l = a.mean(2, keepdims=True); a = np.clip(l + (a - l) * 1.30, 0, 1)
a = a * (sky * np.array([0.86, 0.95, 1.12], np.float32) + (1 - sky) * np.array([1.10, 1.0, 0.92], np.float32))
# the land goes down to a silhouette (the lamps and the fire stay lit): a quiet dark base for the star
Y_ = (np.arange(H, dtype=np.float32) / H)[:, None, None]
lum = a.max(2, keepdims=True); lit = np.clip((lum - 0.42) / 0.30, 0, 1) * np.clip((a[..., :1] - a[..., 2:]) * 4, 0, 1)
lit = np.maximum(lit, cv2.GaussianBlur(lit, (0, 0), 5)[..., None] * 0.8)
dk = np.interp(Y_, [0.0, 0.66, 0.76, 0.88, 1.0], [0.62, 0.62, 0.40, 0.26, 0.12]).astype(np.float32)
cool = np.array([0.80, 0.92, 1.18], np.float32)
a = a * sky + (1 - sky) * (a * dk * cool * (1 - lit) + a * np.array([1.12, 1.0, 0.86], np.float32) * lit)
az, al = [], []
for b in (R.AE.Body.Venus, R.AE.Body.Jupiter): z, h = R.body_altaz(b, tt); az.append(z); al.append(h)
# the flame: a bright warm heart (the lit mask leaves its white core grey)
f_ = R.px(P, *np.load(os.path.join(R.WORK, 'fire.npy'))[:2]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
fl = np.exp(-((xx - f_[0]) / 9) ** 2 - ((yy - f_[1] + 12) / 20) ** 2)[..., None]
a = a * (1 - np.clip(fl * 1.6, 0, 1)) + np.clip(fl * 1.6, 0, 1) * np.array([1.0, 0.86, 0.52], np.float32)
x, y = R.px(P, np.mean(az), np.mean(al)); print('star', x, y, 'sun', lab['sun_alt'])
# the star: a small white core, a round glow, thin rays, the lower one reaching for the town
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = xx - x, yy - y; d = np.hypot(dx, dy)
g = 1.6 / (1 + (d / 13) ** 3.2) + 0.55 / (1 + (d / 42) ** 2.4) + 0.16 / (1 + (d / 150) ** 2.2)
def ray(u, v, L, w): return np.exp(-np.abs(u) / (w * (1 + 0.0 * v))) * np.exp(-np.abs(v) / L)
g += 0.95 * ray(dx, dy, 95, 2.3) + 0.95 * ray(dy, dx, 95, 2.3) + 0.75 * ray(dx, np.maximum(dy, 0), 250, 1.7) * (dy > 0)
r1, r2 = (dx + dy) / math.sqrt(2), (dx - dy) / math.sqrt(2); g += 0.42 * ray(r1, r2, 44, 1.8) + 0.42 * ray(r2, r1, 44, 1.8)
g = g * (sky[..., 0] * 0.95 + 0.05); s = 1 - np.exp(-g[..., None] * np.array([1.25, 1.22, 1.15], np.float32)); a = 1 - (1 - np.clip(a, 0, 1)) * (1 - s)
a = a + np.random.default_rng(3).standard_normal((H, W, 1)).astype(np.float32) * 0.006                  # against banding
im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, f, cy, fill):
    dr = ImageDraw.Draw(im); box = dr.multiline_textbbox((0, 0), text, font=f, align='center', spacing=16)
    X = (W - (box[2] - box[0])) / 2 - box[0]; Y = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((X, Y + 4), text, font=f, fill=(0, 6, 24, 235), align='center', spacing=16)
    sh = sh.filter(ImageFilter.GaussianBlur(15)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((X, Y), text, font=f, fill=fill, align='center', spacing=16)
block('ЯКУ ЗОРЮ', font(112), 800, (255, 255, 255, 255)); block('БАЧИЛИ ВОЛХВИ?', font(82), 940, (255, 214, 130, 255))
block('три наукові версії', font(50, 600), 1600, (244, 240, 230, 255))
im.convert('RGB').save(os.path.join(VID, 'bethlehem_cover.jpg'), quality=94); print('cover')
