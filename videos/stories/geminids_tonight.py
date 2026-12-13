# Сторіз «Сьогодні вночі — Гемініди», 13.12.2026. Запуск з videos/tools: python3 ../stories/geminids_tonight.py
# Пік — під ранок 14.12 (довгота Сонця 262,2°, IMO; ≈ 05–07 за Києвом); до ~120/год у ідеальному небі (IMO ZHR);
# Місяць (18 %) заходить о 19:58 (Київ, astronomy-engine) — не заважає. Кадр — наше відео geminids.mp4 (71 с), художня візуалізація.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, os
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'geminids_tonight.png')
img = Image.new('RGBA', (W, H), (4, 6, 14, 255))
rng = np.random.default_rng(14); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
for _ in range(260):
    x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.choice([0.8, 1.0, 1.4]); a = int(rng.uniform(60, 170))
    sd.ellipse((x - r, y - r, x + r, y + r), fill=(220, 228, 255, a))
img.alpha_composite(st)
fr = Image.open(os.path.join(HERE, 'assets', 'geminids_71.jpg')).convert('RGB')
fr = fr.crop((0, int(0.2 * fr.height), fr.width, int(0.66 * fr.height)))
mask = np.ones((fr.height, W), np.float32); yy = np.arange(fr.height)[:, None] / fr.height
mask *= np.clip(yy / 0.15, 0, 1) * np.clip((1 - yy) / 0.2, 0, 1)
img.paste(fr, (0, 470), Image.fromarray((mask * 255).astype(np.uint8)))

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
def ctext(y, t, font, fill, glow=0):
    d = ImageDraw.Draw(img); w = d.textlength(t, font=font); assert w < W - 50, t; x = (W - w) / 2
    if glow:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).text((x, y), t, font=font, fill=fill + (180,))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow)))
    s = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).text((x + 3, y + 4), t, font=font, fill=(0, 0, 0, 230))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(5))); d.text((x, y), t, font=font, fill=fill)

ctext(120, 'НІЧ З 13 НА 14 ГРУДНЯ', C(40, 700), gold)
ctext(180, 'ГЕМІНІДИ', U(112, 800), white, glow=22)
ctext(330, 'найкращий зорепад року', C(50, 600), white)
rows = [('До ~120 метеорів за годину*', C(46, 700), white),
        ('Найкраще — з 01:00 до світанку', C(44, 600), white),
        ('Місяць зайде о ~20:00 і не заважатиме', C(40, 500), soft),
        None,
        ('Куди дивитися: високо, у будь-який бік', C(40, 600), gold),
        ('Метеори летять від сузір\'я Близнят', C(40, 500), gold),
        None,
        ('Подалі від міських вогнів · 20 хв без телефона,', C(36, 500), soft),
        ('щоб очі звикли до темряви · одягніться тепло', C(36, 500), soft),
        ('*у ідеально темному небі', C(30, 500), (160, 170, 195))]
y = 1210
for r in rows:
    if r is None: y += 28; continue
    ctext(y, *r); y += 58
print('rows end', y)
ctext(1795, 'НЕБОЗВІД', U(36), gold)
d = ImageDraw.Draw(img); cr = 'Художня візуалізація: Небозвід · час київський'; fc = C(22)
d.text(((W - d.textlength(cr, font=fc)) / 2, 1855), cr, font=fc, fill=(150, 158, 180))
img.convert('RGB').save(OUT); print(OUT)
