# «Твій місяць народження», ч. 2 (липень–грудень) — captions and titles over the frames.
# Voice (scene.json parts): voice_all.mp3 = the first read + (from 68.0 s) the re-read of three lines (the opening,
# «Це пил комети Свіфта-Таттла», October: «Оріоніди — це теж пил комети Галлея …»). Video time of each phrase
# from the parts (pauses 0.45 s, 2 s before the question). Up top: the strip of months, the month's name, the phenomenon.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 75.0
HOOK_SIZE = 64
HOOK_Y = 420
CAPTIONS = [
    (-1.0, 2.4, 'hook', 'Знайди свій місяць\nнародження'),
    (2.55, 5.5, 'hook', 'Частина 2:\nвід липня до грудня'),
    (6.76, 9.01, 'cap', 'Найяскравіший Чумацький Шлях'),
    (9.28, 11.65, 'cap', 'У той бік — центр\nнашої Галактики'),
    (11.75, 14.31, 'cap', 'і чорна діра\nв 4 мільйони Сонць'),
    (15.67, 18.42, 'cap', 'Персеїди — до 100 метеорів\nза годину'),
    (18.87, 21.33, 'cap', 'Це пил комети Свіфта — Таттла'),
    (21.78, 24.96, 'cap', 'Її ядро — 26 км завширшки'),
    (27.90, 31.51, 'cap', 'Кілька вечорів поспіль повня\nсходить майже в той самий час'),
    (31.69, 35.04, 'cap', 'хоча зазвичай Місяць щодня\nзапізнюється майже на годину'),
    (36.41, 39.39, 'cap', 'Оріоніди — це теж\nпил комети Галлея'),
    (39.72, 42.66, 'cap', 'Земля проходить крізь\nїї слід двічі на рік:'),
    (42.92, 44.53, 'cap', 'у травні та в жовтні'),
    (45.94, 48.60, 'cap', 'Леоніди — найшвидші\nметеори року'),
    (48.87, 52.76, 'cap', 'А 1966 року —\nсправжня зоряна буря:'),
    (52.92, 54.83, 'cap', 'сорок метеорів щосекунди!'),
    (56.10, 58.77, 'cap', 'Гемініди — найкращий\nзорепад року'),
    (59.05, 63.27, 'cap', 'І найдовша ніч: у Києві —\nмайже 16 годин без Сонця'),
    (63.72, 66.16, 1690, 'Січень — червень —\nу першій частині'),
    (66.49, 67.95, 1690, 'Підпишись на Небозвід'),
    (69.68, 71.4, 'hook', 'А який\nтвій місяць?'),
]
MONTH_T = [(5.85, 14.6, 0), (14.7, 25.3, 1), (25.4, 35.2, 2), (35.4, 44.7, 3), (44.9, 55.1, 4), (55.2, 63.4, 5)]
PHEN = [(5.85, 9.15, 'Найяскравіший Чумацький Шлях'), (9.25, 14.6, 'Центр Галактики'), (14.7, 25.3, 'Персеїди'),
        (25.4, 35.2, 'Місяць урожаю'), (35.4, 44.7, 'Оріоніди'), (44.9, 50.8, 'Леоніди'), (50.9, 55.1, 'Зоряна буря 1966 року'),
        (55.2, 58.9, 'Гемініди'), (59.0, 63.4, 'Найдовша ніч')]
STRIP = ['ЛИП', 'СЕР', 'ВЕР', 'ЖОВ', 'ЛИС', 'ГРУ']
MONTHS = ['Липень', 'Серпень', 'Вересень', 'Жовтень', 'Листопад', 'Грудень']
CREDITS = [(5.9, 9.4, 'Чумацький Шлях: ESO/S. Brunier (CC BY 4.0)'),
           (9.5, 12.4, 'Центр Галактики в інфрачервоному: NASA/JPL-Caltech (Spitzer)'),
           (12.5, 14.6, 'Стрілець A*: EHT Collaboration (CC BY 4.0)'),
           (14.7, 19.1, 'Персеїди, 2021: NASA/Bill Ingalls'),
           (19.2, 25.3, 'Персеїди, 2021: NASA/Bill Ingalls'),
           (25.4, 29.6, 'Місяць урожаю з МКС, 18.09.2024: NASA'),
           (29.7, 35.2, 'Схід повні, 19.08.2024: NASA'),
           (35.4, 37.8, 'Метеор Оріонід, 22.10.2018: Wacool (CC BY-SA 4.0)'),
           (37.9, 39.9, 'Комета Галлея, 1986: NASA/W. Liller'),
           (40.0, 44.7, 'Схема, не в масштабі'),
           (44.9, 55.1, 'Художня візуалізація · справжні зорі Лева'),
           (55.2, 63.4, 'Болід Гемінід, 13.12.2022: Jianfeng Dai/IAU OAE (CC BY 4.0)')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 66.4
SUBSCRIBE_Y = 330
END_CARD = 71.6
END_TITLE = 'Твій місяць\nнародження'
NEXT_TEASE = 'Напиши свій місяць у коментарях'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'birth_month2', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0, blur=8):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor, align='center', spacing=8)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=8)
    img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def _out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

# counters: (from, to, count from, count to, kind, label, colour); kind: 'km' 152.1 -> 147.1, 'year', 'int', 'x'
COUNTERS = [
    (12.3, 14.45, 0, 4_000_000, 'int', 'мас Сонця · чорна діра Стрілець A*', SUN_C),
    (16.7, 18.6, 0, 100, 'upto', 'метеорів за годину', SUN_C),
    (21.9, 25.1, 0, 26, 'km', 'ядро комети Свіфта — Таттла', (235, 245, 255)),
    (46.7, 50.75, 0, 70, 'kms', 'швидкість Леонід', SUN_C),
    (52.95, 55.0, 0, 40, 'int', 'метеорів щосекунди · 17.11.1966', SUN_C),
]
COUNT_Y = 1215

def _count_text(kind, v):
    if kind == 'int': return f'{int(round(v)):,}'.replace(',', '\u202f')
    if kind == 'upto': return f'до {int(round(v))}'
    if kind == 'kms': return f'≈ {int(round(v))} км/с'
    if kind == 'mkm': return f'{v:.1f}'.replace('.', ',') + ' млн км'
    if kind == 'km': return f'≈ {int(round(v))} км'
    if kind == 'x': return f'×{v:.1f}'.replace('.0', '').replace('.', ',')
    if kind == 'year':
        y = int(round(v))
        return f'{-y} р. до н. е.' if y <= 0 else f'{y} р.'
    return str(int(round(v)))

def _shimmer_text(img, xy, s, fnt, fill, alpha, k):
    # the month's name with a light running across it once (k: 0..1 the band's way, outside it: plain text)
    _text(img, xy, s, fnt, fill, alpha=alpha)
    if not 0 < k < 1 or alpha <= 0: return
    d0 = ImageDraw.Draw(Image.new('L', (1, 1))); b = d0.textbbox(xy, s, font=fnt, anchor='mm')
    m = Image.new('L', img.size, 0); ImageDraw.Draw(m).text(xy, s, font=fnt, fill=255, anchor='mm')
    w = b[2] - b[0]; cx = b[0] - 80 + (w + 160) * k
    band = Image.new('L', img.size, 0); bd = ImageDraw.Draw(band)
    for i in range(-60, 61, 4):
        v = int(255 * (1 - abs(i) / 60) ** 1.5 * alpha * 0.85)
        bd.polygon([(cx + i - 30, b[1] - 10), (cx + i + 4 - 30, b[1] - 10), (cx + i + 4 + 30, b[3] + 10), (cx + i + 30, b[3] + 10)], fill=v)
    from PIL import ImageChops
    a = ImageChops.multiply(m, band)
    lay = Image.new('RGBA', img.size, (255, 248, 228, 0)); lay.putalpha(a)
    img.alpha_composite(lay)

def DRAW(img, t, H_):
    f_strip = H_['font']('Commissioner.ttf', 30, 700)
    f_month = H_['font']('Unbounded.ttf', 92, 600)
    f_phen = H_['font']('Commissioner.ttf', 42, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    cur = None
    for a, b, k in MONTH_T:
        if a - 0.5 <= t < b + 0.5: cur = (a, b, k)
    # the strip of months: shows while a month is on
    sa = _fade(t, MONTH_T[0][0], MONTH_T[-1][1], 0.6)
    if sa > 0:
        n = len(STRIP); x0, dx, y = 540 - 2.5 * 150, 150, 262
        for i, s in enumerate(STRIP):
            on = 0.0
            for a, b, k in MONTH_T:
                if k == i: on = max(on, _fade(t, a, b, 0.35))
            done = any(k == i and t >= b for a, b, k in MONTH_T)
            col = tuple(int(c0 + (c1 - c0) * on) for c0, c1 in zip((150, 158, 178) if not done else (205, 212, 228), SUN_C))
            _text(img, (x0 + i * dx, y), s, f_strip, col, alpha=sa * (0.55 + 0.45 * max(on, 0.6 if done else 0)), blur=6)
            if on > 0:
                d = ImageDraw.Draw(img)
                d.rounded_rectangle((x0 + i * dx - 30 * on, y + 24, x0 + i * dx + 30 * on, y + 29), radius=3, fill=SUN_C + (int(255 * on * sa),))
    # the month's name: rises into place as it's said
    if cur:
        a, b, k = cur
        al = _fade(t, a, b, 0.35)
        if al > 0:
            rise = 30 * (1 - _out((t - a) / 0.6))
            _shimmer_text(img, (540, 372 + rise), MONTHS[k], f_month, SUN_C, al, (t - a - 0.35) / 0.8)
    for a, b, s in PHEN:
        al = _fade(t, a, b, 0.35)
        if al > 0:
            rise = 18 * (1 - _out((t - a - 0.15) / 0.6))
            _text(img, (540, 470 + rise), s, f_phen, (240, 242, 248), alpha=al * min(1.0, max(0.0, (t - a - 0.1) / 0.35)))
    # counters (eased: fast, then settling on the value)
    f_cnt = H_['font']('Unbounded.ttf', 80, 600)
    for a, b, v0, v1, kind, label, col in COUNTERS:
        al = _fade(t, a, b, 0.35)
        if al <= 0: continue
        x = _out((t - a) / max(0.8, (b - a) * 0.55))
        v = v0 + (v1 - v0) * x
        if kind == 'x' and x < 1: v = 1.0 + round((v - 1.0) * 10) / 10
        _text(img, (540, COUNT_Y + 18 * (1 - _out((t - a) / 0.5))), _count_text(kind, v), f_cnt, col, alpha=al)
        _text(img, (540, COUNT_Y + 78), label, f_sm, GREY, alpha=al, blur=6)
    L = _lab(t)
    # October: the schematic's labels
    if L.get('shot') == 'oct3':
        al = _fade(t, 39.8, 45.1, 0.4)
        if al > 0:
            sx, sy = L['sun']; _text(img, (sx, sy + 62), 'Сонце', f_sm, SUN_C, alpha=al, blur=6)
            ex, ey = L['earth']; _text(img, (ex, ey - 40), 'Земля', f_sm, (170, 205, 255), alpha=al, blur=6)
            tx, ty = 1050, 640; _text(img, (tx, ty), 'пиловий слід\nкомети Галлея', f_sm, (240, 215, 165), alpha=al * _fade(t, 40.4, 45.1, 0.5), anchor='rm', blur=6)
            for key, txt, t0, dx in (('may', 'травень · Ета-Акваріди', 42.85, 1), ('oct', 'жовтень · Оріоніди', 43.85, -1)):
                x, y = L[key]
                _text(img, (x + dx * 20, y + 70), txt, f_sm, SUN_C, alpha=al * _fade(t, t0, 45.1, 0.35), blur=6)
    # September: how much later the full Moon rises each evening
    al = _fade(t, 31.8, 35.1, 0.4)
    if al > 0:
        f_big = H_['font']('Unbounded.ttf', 64, 600)
        _text(img, (540, 625), 'щовечора сходить пізніше:', f_sm, GREY, alpha=al, blur=6)
        _text(img, (300, 710), '≈ 50 хв', f_big, (235, 240, 250), alpha=al)
        _text(img, (300, 772), 'зазвичай', f_sm, GREY, alpha=al, blur=6)
        a2 = al * min(1.0, max(0.0, (t - 32.6) / 0.4))
        _text(img, (780, 710), '≈ 20 хв', f_big, SUN_C, alpha=a2)
        _text(img, (780, 772), 'Місяць урожаю', f_sm, SUN_C, alpha=a2, blur=6)
    # December: the day and the night of the winter solstice in Kyiv, on a 24-hour dial
    al = _fade(t, 59.2, 63.35, 0.45)
    if al > 0:
        cx, cy, R = 540, 1010, 175
        k = _out((t - 59.3) / 1.2)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.ellipse((cx - R - 30, cy - R - 30, cx + R + 30, cy + R + 30), fill=(4, 8, 20, int(150 * al)))
        # day (≈ 8 h) on top round noon, night (≈ 16 h) the rest; the arcs draw themselves
        day0, day1 = -90 - 60, -90 + 60
        d.arc((cx - R, cy - R, cx + R, cy + R), day0, day0 + 120 * k, fill=SUN_C + (int(255 * al),), width=30)
        d.arc((cx - R, cy - R, cx + R, cy + R), day1, day1 + 240 * k, fill=(60, 95, 190, int(255 * al)), width=30)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
        f_big = H_['font']('Unbounded.ttf', 70, 600)
        a2 = al * min(1.0, max(0.0, (t - 60.2) / 0.5))
        _text(img, (cx, cy - 22), '16 год', f_big, (175, 205, 255), alpha=a2)
        _text(img, (cx, cy + 46), 'ночі', f_sm, (175, 205, 255), alpha=a2, blur=6)
        _text(img, (cx, cy - R - 62), 'день ≈ 8 год', f_sm, SUN_C, alpha=a2, blur=6)
