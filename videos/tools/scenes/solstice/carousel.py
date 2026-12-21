# Карусель «Найдовша ніч року» (21.12.2026): 8 слайдів 1080 × 1350 (4:5) для FB/IG.
# Фон — кадри відео «Найдовша ніч року» (work/solstice/frames, без титрів; рендер render.py, NASA Blue/Black Marble).
# Усі числа — розрахунок ephem (див. posts.md).
#   python3 scenes/solstice/carousel.py   -> videos/solstice_carousel/01.jpg … 08.jpg
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import compose as C
FR = os.path.join(TOOLS, 'work', 'solstice', 'frames'); OUT = os.path.join(TOOLS, '..', 'solstice_carousel')
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1350
SUN = (243, 185, 100); ICE = (170, 215, 255)
N = 8
f_kick = C.font('Commissioner.ttf', 34, 600)
f_title = C.font('Unbounded.ttf', 58, 600)
f_big = C.font('Unbounded.ttf', 140, 700)
f_body = C.font('Commissioner.ttf', 40, 500)
f_row = C.font('Commissioner.ttf', 44, 600)
f_rown = C.font('Unbounded.ttf', 44, 600)
f_small = C.font('Commissioner.ttf', 24, 500)
f_hook = C.font('Unbounded.ttf', 84, 700)
CREDIT = 'Художня візуалізація · Земля: NASA Blue Marble, Black Marble · розрахунок для 21.12.2026'

def bg(frame, fy=0.5):
    im = Image.open(os.path.join(FR, f'f_{frame:05d}.jpg')).convert('RGB')
    y = int((im.height - H) * fy)
    return im.crop((0, y, W, y + H))

def shade(img, y0, y1, top=0.0):
    yy = np.arange(H)[:, None].astype(np.float32)
    g = np.clip((yy - y0) / (y1 - y0), 0, 1) ** 1.3 * 0.92
    if top > 0: g = np.maximum(g, np.clip((260 - yy) / 260, 0, 1) * top)
    a = np.asarray(img).astype(np.float32) * (1 - g[..., None]) + np.array([6, 8, 14]) * g[..., None]
    return Image.fromarray(a.astype(np.uint8))

def text(img, xy, s, f, fill, anchor='la', spacing=10, shadow=True):
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=f, fill=(0, 0, 0, 210), anchor=anchor, spacing=spacing)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(img).multiline_text(xy, s, font=f, fill=fill, anchor=anchor, spacing=spacing)

def logo(img, cy=64, size=52):
    lay, _ = C.logo_layer(size)
    img.alpha_composite(lay, (int(70 - size * 0.6), int(cy - lay.size[1] / 2)))

def chrome(img, n):
    text(img, (70, H - 46), CREDIT, f_small, (150, 158, 175), shadow=False)
    text(img, (W - 60, 52), f'{n}/{N}', f_kick, (220, 226, 240), anchor='ra')
    logo(img)
    return img

def slide(frame, kicker, big, title, body, n, fy=0.5, top=760, big_col=(255, 255, 255), fbig=None):
    img = shade(bg(frame, fy), top - 300, top + 140, top=0.5).convert('RGBA')
    x = 70
    text(img, (x, top - 175), kicker.upper(), f_kick, SUN)
    text(img, (x - 6, top - 140 + (30 if fbig else 0)), big, fbig or f_big, big_col)
    text(img, (x, top + 50), title, f_title, (255, 255, 255), spacing=12)
    text(img, (x, top + 50 + 74 * (title.count('\n') + 1) + 22), body, f_body, (215, 222, 236), spacing=12)
    return chrome(img, n)

def main():
    S = []
    # 1 — the hook
    img = shade(bg(120, 0.55), 420, 1000, top=0.5).convert('RGBA')
    text(img, (70, 700), '21 ГРУДНЯ · 22:50 ЗА КИЄВОМ', f_kick, SUN)
    text(img, (66, 760), 'Найдовша\nніч року', f_hook, (255, 255, 255), spacing=16)
    text(img, (70, 1010), '7 фактів про зимове сонцестояння  »', f_body, (215, 222, 236))
    S.append(chrome(img, 1))
    # 2 — why
    S.append(slide(420, 'чому так', '23,44°', 'Нахил земної осі',
                   'Сьогодні північна півкуля найбільше\nвідвернута від Сонця. Опівдні воно\nв зеніті над тропіком Козерога.', 2, fy=0.45, big_col=SUN))
    # 3 — the polar night
    S.append(slide(560, 'за полярним колом', '0 год', 'Полярна ніч',
                   'Сонце там сьогодні не сходить зовсім.\nА на Північному полюсі його не видно\nз кінця вересня до середини березня.', 3, fy=0.3, big_col=ICE))
    # 4 — day length in Ukraine (a table)
    img = shade(bg(700, 0.35), 260, 640, top=0.5).convert('RGBA')
    text(img, (70, 300), 'ТРИВАЛІСТЬ ДНЯ 21 ГРУДНЯ', f_kick, SUN)
    text(img, (70, 350), 'Найкоротший день\nв Україні', f_title, (255, 255, 255), spacing=12)
    rows = [('Чернігів', '7 год 50 хв'), ('Київ', '8 год 00 хв'), ('Харків', '8 год 05 хв'), ('Львів', '8 год 06 хв'),
            ('Ужгород', '8 год 17 хв'), ('Одеса', '8 год 35 хв'), ('Ялта', '8 год 50 хв')]
    y = 560
    for i, (c, v) in enumerate(rows):
        if i: ImageDraw.Draw(img).line((70, y - 18, W - 70, y - 18), fill=(255, 255, 255, 40), width=1)
        text(img, (70, y), c, f_row, (255, 255, 255))
        text(img, (W - 70, y), v, f_rown, ICE if i == 0 else (SUN if i == len(rows) - 1 else (230, 234, 244)), anchor='ra')
        y += 92
    S.append(chrome(img, 4))
    # 5 — the noon Sun over Kyiv
    S.append(slide(760, 'опівдні над києвом', '16°', 'Так низько стоїть Сонце',
                   '21 червня воно піднімається на 63°,\nа день триває 16 год 27 хв —\nудвічі довше, ніж сьогодні.', 5, fy=0.3, big_col=SUN))
    # 6 — the earliest sunset has passed
    S.append(slide(1080, 'найраніший захід уже був', '15:53', '12 грудня, Київ',
                   'Вечори вже довшають. А от ранки\nтемнішатимуть до 31 грудня (схід о 07:58):\nтак діють еліптична орбіта й нахил осі.', 6, fy=0.6, big_col=SUN))
    # 7 — the other hemisphere
    S.append(slide(330, 'а в мельбурні', '14 год 47 хв', 'Найдовший день',
                   'У Південній півкулі сьогодні\nлітнє сонцестояння — там\nсамий розпал літа.', 7, fy=0.55, big_col=SUN, fbig=C.font('Unbounded.ttf', 96, 700)))
    # 8 — the light comes back
    img = slide(1680, 'відтепер день прибуває', '+1 год', 'До кінця січня',
                '31 січня — 9 год 14 хв\n28 лютого — 10 год 52 хв\n20 березня — 12 год 09 хв', 8, fy=0.95, top=860, big_col=SUN)
    text(img, (70, 1225), 'З поверненням світла! Збережіть, щоб не забути', f_body, (255, 255, 255))
    S.append(img)
    for i, im in enumerate(S, 1):
        im.convert('RGB').save(os.path.join(OUT, f'{i:02d}.jpg'), quality=92)
    print('slides', len(S))

if __name__ == '__main__':
    main()
