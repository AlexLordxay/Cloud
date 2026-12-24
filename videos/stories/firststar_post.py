# Допис на 24.12.2026 (4:5, 1080×1350): «Сьогодні — перша зоря», час для 26 міст; те саме небо, що в сторіз (firststar_today.py)
#   python3 firststar_post.py  -> firststar_post.jpg
import os, sys
sys.argv = ['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import firststar_today as S
from PIL import Image, ImageDraw, ImageFilter
import render as R
W, H, CROP = 1080, 1350, 285
Y0, ROW = 372, 51; BOX = (56, Y0 - 26, 1024, Y0 + 13 * ROW + 16)
im, lab = R.sky_view(12.0, 16 * 60 + 31.5, 51.0, 16.5, 56.7); p = lab['capella']
im = R.star_glow(im, p, 1.2); im = Image.fromarray(R.to_u8(im)).crop((0, CROP, W, CROP + H)); p = (p[0], p[1] - CROP)
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(BOX, radius=42, fill=255)
im.paste(Image.blend(im.filter(ImageFilter.GaussianBlur(26)), Image.new('RGB', (W, H), (8, 14, 44)), 0.62), (0, 0), m)
d = ImageDraw.Draw(im, 'RGBA'); d.rounded_rectangle(BOX, radius=42, outline=(255, 255, 255, 54), width=2)
lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); f = S.font; C = S.COM
def c(y, s, fnt, col): d.text((W / 2, y), s, font=fnt, fill=col + (255,), anchor='mm')
c(74, 'СЬОГОДНІ · СВЯТВЕЧІР', f(44, 600), S.GOLD); c(164, 'ПЕРША ЗОРЯ', f(100, 700), S.WHITE)
d.text((p[0] + 42, p[1] + 2), 'Капелла', font=f(34, 600, C), fill=(255, 255, 255, 240), anchor='lm')
T = sorted(S.times(), key=lambda q: q[1]); fc, ft, fs = f(37, 500, C), f(39, 700, C), f(32, 500, C)
for i, (n, t) in enumerate(T):
    k, r = divmod(i, 13); x0, x1 = ((96, 506), (574, 984))[k]; y = Y0 + r * ROW + ROW / 2 - 4
    d.text((x0, y), n, font=fs if len(n) > 14 else fc, fill=S.SOFT + (255,), anchor='lm'); d.text((x1, y), t, font=ft, fill=S.GOLD + (255,), anchor='rm')
    if r < 12: d.line((x0, y + ROW / 2, x1, y + ROW / 2), fill=(255, 255, 255, 26), width=1)
d.line((540, Y0, 540, Y0 + 13 * ROW - 8), fill=(255, 255, 255, 46), width=2)
c(1240, 'Шукайте на північному сході, над повним Місяцем', f(38, 600, C), S.WHITE)
c(1294, 'час київський · за ясного неба · nebozvid.com.ua', f(28, 500, C), S.SOFT)
a = lay.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.5))); a.paste(a.point(lambda v: v // 3), (0, 0), m)
sh = Image.new('RGBA', (W, H), (4, 10, 34, 0)); sh.putalpha(a); im.paste(sh, (0, 0), sh); im.paste(lay, (0, 0), lay)
im.save(os.path.join(S.HERE, 'firststar_post.jpg'), quality=95); print('post', p, lab['moon'][1] - CROP)
