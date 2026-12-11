# Сторіз «Нас уже 11 000 у Facebook!» (11.12.2026; на основі thanks5000_fb.py). Запуск з videos/tools: python3 ../stories/thanks11000_fb.py
# Тло — кадр 5 с із нашого відео «Гемініди» (stories/assets/geminids_f5.png, власний рендер), логотип і підпис-кредит прибрано.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import numpy as np, cv2
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'thanks11000_fb.png')
bg = cv2.imread(os.path.join(HERE, 'assets', 'geminids_f5.png'))
# remove the burnt-in logo (top) and the credit line (bottom): bright text pixels in those bands, inpainted
mask = np.zeros(bg.shape[:2], np.uint8)
g = cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY)
for y0, y1, x0, x1 in ((130, 215, 330, 750), (1800, 1860, 60, 1020)):
    band = g[y0:y1, x0:x1]
    m = (band > np.median(band) + 18).astype(np.uint8) * 255
    mask[y0:y1, x0:x1] = cv2.dilate(m, np.ones((7, 7), np.uint8))
bg = cv2.inpaint(bg, mask, 9, cv2.INPAINT_TELEA)
img = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert('RGBA')
# darken the sky under the title a little and the lake under the text, for legibility
yy = np.arange(H)[:, None]
dark = (np.clip(1 - yy / 760, 0, 1) * 0.45 + np.exp(-((yy - 1330) / 260.0) ** 2) * 0.35)
ov = np.zeros((H, W, 4), np.uint8); ov[..., 3] = np.broadcast_to(dark * 255, (H, W)).astype(np.uint8)
img.alpha_composite(Image.fromarray(ov))

def U(sz, w=700):
    f = ImageFont.truetype(os.path.join(HERE, '..', 'tools', 'fonts', 'Unbounded.ttf'), sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def C(sz, w=500):
    f = ImageFont.truetype(os.path.join(HERE, '..', 'tools', 'fonts', 'Commissioner.ttf'), sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
gold, white, soft = (255, 214, 140), (255, 255, 255), (215, 222, 240)

def ctext(y, t, font, fill, glow=0, shadow=True):
    d = ImageDraw.Draw(img)
    w = d.textlength(t, font=font); x = (W - w) / 2
    if glow:
        g_ = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g_).text((x, y), t, font=font, fill=fill + (200,))
        img.alpha_composite(g_.filter(ImageFilter.GaussianBlur(glow)))
    if shadow:
        s = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(s).text((x + 3, y + 4), t, font=font, fill=(0, 0, 0, 230))
        img.alpha_composite(s.filter(ImageFilter.GaussianBlur(6)))
    d.text((x, y), t, font=font, fill=fill)

ctext(90, 'НАС УЖЕ', U(64), white)
f = U(215, 800); n = '11 000'
assert ImageDraw.Draw(img).textlength(n, font=f) < W - 70, 'the number is wider than the frame'
ctext(180, n, f, gold, glow=28)
ctext(470, 'У FACEBOOK', U(58), white)
ctext(545, 'ДЯКУЄМО!', U(84), white)
body = [('Одинадцять тисяч людей,', 600, white), ('які разом дивляться на небо', 600, white), None,
        ('Дякуємо, що дивитеся, коментуєте', 500, soft), ('й ділитеся нашими відео.', 500, soft), None,
        ('А в ніч на 14 грудня —', 600, gold), ('дивимося Гемініди разом!', 600, gold)]
y = 1150
for b in body:
    if b: ctext(y, b[0], C(44, b[1]), b[2]); y += 56
    else: y += 30
print('body ends at', y)
ctext(1850, 'nebozvid.com.ua', C(34), soft)
img.convert('RGB').save(OUT)
print(OUT)
