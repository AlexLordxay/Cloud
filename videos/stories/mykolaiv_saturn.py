# Сторіз «Сатурн у телескоп — Миколаївська обсерваторія, 13.12.2026». Запуск з videos/tools: python3 ../stories/mykolaiv_saturn.py
# Дані — з анонсу @mykolaiv_observatory (13 грудня, початок 16:20, Сатурн, Уран, Місяць, зоря; музей, чаювання;
# запис у директ). Ціну й телефон автор просив не писати. Кільця: нахил 6,1° до Землі 13.12.2026 (astronomy-engine).
# Кадр Сатурна — з нашого відео saturn_rings.mp4 (11 с): візуалізація Небозводу, текстури Solar System Scope (CC BY 4.0), тло ESO/S. Brunier.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, os
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'mykolaiv_saturn.png')
img = Image.new('RGBA', (W, H), (4, 6, 14, 255))
rng = np.random.default_rng(13); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
for _ in range(260):
    x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.choice([0.8, 1.0, 1.4]); a = int(rng.uniform(60, 170))
    sd.ellipse((x - r, y - r, x + r, y + r), fill=(220, 228, 255, a))
img.alpha_composite(st)
# Saturn from our video: the planet with its rings almost edge-on, faded into the night at the top and bottom
fr = Image.open(os.path.join(HERE, 'assets', 'saturn_rings_edge.jpg')).convert('RGB')
fr = fr.convert('RGBA').rotate(-14, resample=Image.BICUBIC, center=(500, 957))   # a little on its side
rot_alpha = fr.getchannel('A').filter(ImageFilter.GaussianBlur(40))
fr = fr.convert('RGB')
box = (0, int(0.29 * fr.height), fr.width, int(0.665 * fr.height))
fr = fr.crop(box); rot_alpha = rot_alpha.crop(box)
fr = fr.resize((W, round(fr.height * W / fr.width)), Image.LANCZOS)
fa = np.asarray(fr).astype(np.float32); fa = np.clip(fa * 1.05, 0, 255).astype(np.uint8); fr = Image.fromarray(fa)
mask = np.ones((fr.height, W), np.float32); yy = np.arange(fr.height)[:, None] / fr.height
mask *= np.clip(yy / 0.16, 0, 1) * np.clip((0.86 - yy) / 0.2, 0, 1) ** 1.5   # the lower half sinks into the night
mask *= np.clip((np.asarray(rot_alpha, np.float32) / 255 - 0.5) * 2, 0, 1)   # no hard frame edges after the tilt
# the video's Milky Way behind Saturn would show as a patch: darken it to our sky, keep the bright planet and rings
lum = fa.mean(-1) / 255; keep = np.clip((lum - 0.1) / 0.15, 0, 1)
mask *= keep * 0.95 + 0.05
y0 = 500
img.paste(fr, (0, y0), Image.fromarray((mask * 255).astype(np.uint8)))

def U(sz, w=700):
    f = ImageFont.truetype('fonts/Unbounded.ttf', sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def C(sz, w=500):
    f = ImageFont.truetype('fonts/Commissioner.ttf', sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
gold, white, soft = (255, 214, 140), (255, 255, 255), (205, 214, 236)
def ctext(y, t, font, fill, glow=0, x=None):
    d = ImageDraw.Draw(img); w = d.textlength(t, font=font); assert w < W - 50, t; x = (W - w) / 2 if x is None else x
    if glow:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).text((x, y), t, font=font, fill=fill + (180,))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow)))
    s = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).text((x + 3, y + 4), t, font=font, fill=(0, 0, 0, 230))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(5))); d.text((x, y), t, font=font, fill=fill)

ctext(120, 'СЬОГОДНІ · 13 ГРУДНЯ', C(40, 700), gold)
ctext(180, 'САТУРН', U(118, 800), white, glow=22)
ctext(330, 'у телескоп обсерваторії', C(50, 600), white)
ctext(398, 'Миколаївська астрономічна обсерваторія', C(38, 500), soft)
rows = [('Вечірня екскурсія з чаюванням · о 16:20', C(44, 700), white),
        ('У телескоп: Сатурн, Уран, Місяць і зорі', C(42, 500), soft),
        ('Музей обсерваторії й прогулянка зоряним небом', C(38, 500), soft),
        None,
        ('Кільця Сатурна зараз розкриті лише на 6° —', C(40, 600), gold),
        ('рідкісний вигляд, майже «ребром»', C(40, 600), gold),
        None,
        ('Запис — у директ:', C(44, 700), white, 0, 'left'),   # left edge of the block; the @mykolaiv_observatory sticker goes to its right
        None,
        ('Одягайтеся тепло: частина — надворі', C(36, 500), soft),
        ('Час може змінитися через графіки відключень', C(32, 500), (160, 170, 195))]
y = 1230
for r in rows:
    if r is None: y += 28; continue
    if len(r) > 4:
        lx = (W - ImageDraw.Draw(img).textlength('Музей обсерваторії й прогулянка зоряним небом', font=C(38, 500))) / 2
        ctext(y, r[0], r[1], r[2], x=lx)
    else: ctext(y, *r)
    y += 58
print('rows end', y)
ctext(1795, 'НЕБОЗВІД', U(36), gold)
d = ImageDraw.Draw(img); cr = 'Сатурн: візуалізація Небозводу · текстури Solar System Scope (CC BY 4.0) · тло ESO'; fc = C(22)
d.text(((W - d.textlength(cr, font=fc)) / 2, 1855), cr, font=fc, fill=(150, 158, 180))
img.convert('RGB').save(OUT); print(OUT)
