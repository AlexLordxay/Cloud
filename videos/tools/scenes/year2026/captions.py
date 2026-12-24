# «Скільки ми пролетіли за 2026 рік» — captions, the odometer and the labels (render.py writes the positions to
# work/year2026/labels.json). The voice is cut into 7 parts with pauses between (scene.json); times below are on the video clock.
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = json.load(open(os.path.join(HERE, 'scene.json')))
DURATION = SCENE['duration']; T = SCENE['times']
HOOK_SIZE = 66
HOOK_Y = 1420
CAPTIONS = [
    (-1.0, 3.55, 'hook', 'Скільки ви пролетіли\nза 2026 рік?'),
    (3.75, 6.25, 'cap', 'Майже 12 мільярдів кілометрів'),
    (6.45, 7.95, 'cap', 'І навіть не помітили'),
    (8.35, 11.05, 'cap', 'Земля обертається'),
    (11.25, 15.75, 'cap', 'Лише на цьому ми намотали\nпонад 9 мільйонів км'),
    (16.0, 19.3, 'cap', 'Це 12 разів до Місяця й назад'),
    (19.7, 22.75, 'cap', 'Водночас Земля мчить\nнавколо Сонця'),
    (22.95, 24.95, 'cap', '30 кілометрів щосекунди'),
    (25.2, 28.6, 'cap', 'За рік — 939 мільйонів км'),
    (28.95, 32.25, 'cap', 'А Сонце несе нас навколо\nцентру Галактики'),
    (32.4, 34.4, 'cap', 'Це ще 7 мільярдів км'),
    (34.6, 38.7, 'cap', 'А повне коло триває\n230 мільйонів років'),
    (39.0, 41.3, 'cap', 'І сама Галактика теж летить'),
    (41.5, 44.35, 'cap', 'Якщо скласти всі рухи разом…'),
    (44.5, 49.1, 'cap', 'ми мчимо крізь Всесвіт\nзі швидкістю 370 км/с'),
    (49.85, 52.75, 'cap', 'Там, де ви зустрічали\nминулий Новий рік,'),
    (52.85, 54.4, 'cap', 'тепер порожнеча'),
    (54.7, 57.4, 'cap', 'І ми туди вже ніколи\nне повернемося'),
    (58.15, 60.85, 'hook', 'З новим колом\nнавколо Сонця!'),
]
NAMES = []
SUBS = []
CREDITS = [(0.2, 8.1, 'Земля: NASA · зорі: NASA/GSFC SVS · напрям руху: Planck'),
           (8.4, 15.7, '365 витків — 365 днів · відстань — для широти Києва'),
           (16.0, 19.4, 'Місяць: NASA/LRO · нитки — умовний образ шляху'),
           (19.7, 28.7, 'Положення планет у 2026 році — розрахунок Astronomy Engine'),
           (29.0, 38.9, '3D-модель Галактики за ілюстрацією NASA/JPL-Caltech/R. Hurt'),
           (39.1, 43.9, 'Далекі галактики: Hubble UDF — NASA, ESA, S. Beckwith'),
           (44.2, 49.5, 'Розміри планет збільшено, шлях стиснуто у 5 разів'),
           (49.8, 57.6, 'Положення Землі й Сонця на 1.01.2026, 00:00 за Києвом — розрахунок'),
           (57.9, 60.9, 'Земля: NASA Black Marble · 3D-візуалізація')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 35.6
SUBSCRIBE_Y = 560
END_CARD = 61.0
END_TITLE = 'Щасливого\n2027-го!'
NEXT_TEASE = 'Не проґав наступне відео'
_LP = os.path.join(HERE, '..', '..', 'work', 'year2026', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100); GREY = (205, 212, 226)
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
KM_SPIN, KM_ORBIT, KM_GAL, KM_ALL = 9_358_000, 939_210_000, 7_253_000_000, 11_663_000_000

def _sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _fade(t, a, b, d=0.35): return _sm(min((t - a) / d, (b - t) / d))
def _lab(t): return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0, spacing=8, blur=7):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(225 * alpha)), anchor=anchor, align='center', spacing=spacing)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=spacing)
    img.alpha_composite(lay)

# ---- the odometer: digit wheels with real motion blur
_W = {}
def _wheel(size, H_):
    if size not in _W:
        f = H_['font']('Unbounded.ttf', size, 600); d = ImageDraw.Draw(Image.new('L', (1, 1)))
        w = int(max(d.textlength(c, font=f) for c in '0123456789') - size * 0.01); h = int(size * 1.28)
        im = Image.new('L', (w, h * 12), 0); dr = ImageDraw.Draw(im)
        for i in range(12): dr.text((w / 2, h * i + h / 2), str(i % 10), font=f, fill=255, anchor='mm')
        _W[size] = (np.asarray(im, np.float32) / 255, w, h)
    return _W[size]

def odometer(img, v0, v1, cy, H_, size=84, alpha=1.0, digits=None, fill=SUN_C):
    """the number rolls from v0 to v1 during this frame (drawn with that blur)"""
    if alpha <= 0: return
    S, w, h = _wheel(size, H_); gap = int(size * 0.34)
    n = digits or len(str(int(max(v1, 1))))
    tot = n * w + ((n - 1) // 3) * gap; x = (1080 - tot) / 2
    M = np.zeros((h, int(tot) + 4), np.float32)
    px = 0
    for k in range(n - 1, -1, -1):
        p = 10.0 ** k
        def pos(v):
            q = v / p; b = math.floor(q)
            if k == 0: return q
            low = (v / (p / 10)) % 10                       # it turns over just before the wheel to its right goes 9 -> 0
            return b + max(0.0, (low - 9.9) * 10)
        a, b = pos(v0), pos(v1)
        m = 8 if b - a > 0.05 else 1
        if b - a > 0.12: b = math.floor(b) + 0.045; a, m = b - 0.09, 5          # too fast to follow: the digits flicker, still legible
        acc = np.zeros((h, w), np.float32)
        for j in range(m):
            y = ((a + (b - a) * (j + 0.5) / m) % 10) * h; i = int(y); fr = y - i
            acc += S[i:i + h] * (1 - fr) + S[i + 1:i + 1 + h] * fr
        acc /= m
        if v1 < p and k > 0: acc = acc * 0.0
        M[:, px:px + w] = np.maximum(M[:, px:px + w], acc); px += w + (gap if k % 3 == 0 and k > 0 else 0)
    # the wheels are lit from the middle: the digits fade towards the slot's edges
    yy = np.abs((np.arange(h) + 0.5) / h - 0.5) * 2; M *= (1 - np.clip((yy - 0.72) / 0.28, 0, 1) ** 1.5)[:, None]
    M = np.clip(M, 0, 1); x0, y0 = int(x), int(cy - h / 2)
    a8 = Image.fromarray((M * 255 * alpha).astype(np.uint8))
    sh = Image.new('L', img.size, 0); sh.paste(a8, (x0, y0 + 3)); sh = sh.filter(ImageFilter.GaussianBlur(9)).point(lambda q: min(255, int(q * 1.5)))
    blk = Image.new('RGBA', img.size, (0, 0, 0, 255)); blk.putalpha(sh); img.alpha_composite(blk)
    col = Image.new('RGBA', a8.size, fill + (255,)); col.putalpha(a8); img.alpha_composite(col, (x0, y0))

def _date(day):
    d = int(min(364, max(0, day))); m = 0
    while d >= MDAYS[m]: d -= MDAYS[m]; m += 1
    return f'{d + 1} {MONTHS[m]} 2026'

def DRAW(img, t, H_):
    f = H_['font']; small = H_['f_end3']; dt = 1 / 30
    def odo(fn, a, b, label, y=330, size=84, digits=None, ly=92):
        al = _fade(t, a, b)
        if al > 0:
            odometer(img, fn(t - dt * 0.6), fn(t), y, H_, size, al, digits)
            if label: _text(img, (540, y + ly), label, small, GREY, alpha=al)
    # the whole year in one number
    odo(lambda q: KM_ALL * (1 - (1 - min(1.0, max(0.0, (q + 0.6) / 5.9))) ** 2.6), -1, 7.95, 'кілометрів', digits=11)
    # the turning Earth
    odo(lambda q: KM_SPIN * min(1.0, _lab(q).get('turns', 365.0 if q > 12 else 0.0) / 365.0), 8.9, 15.85, 'км — обертання Землі')
    # to the Moon and back: 12 times
    al = _fade(t, 16.05, 19.35)
    if al > 0:
        n = min(12, 1 + int(max(0.0, (t - 16.25) / 2.35) * 11.99))
        _text(img, (540, 330), f'× {n}', H_['f_tick'], SUN_C, alpha=al); _text(img, (540, 422), 'до Місяця й назад', small, GREY, alpha=al)
    # the orbit, day by day
    day = _lab(t).get('day', 364.9 if t > 25 else 0.0)
    odo(lambda q: KM_ORBIT * min(1.0, _lab(q).get('day', 365.0 if q > 25 else 0.0) / 365.0), 19.75, 28.95, 'км навколо Сонця', digits=9)
    al = _fade(t, 19.75, 28.95)
    if al > 0: _text(img, (540, 478), _date(day), H_['f_end2'], (255, 255, 255), alpha=al)
    # round the centre of the Galaxy
    odo(lambda q: KM_GAL * (1 - (1 - min(1.0, max(0.0, (q - 29.3) / 4.6))) ** 2.4), 29.3, 34.45, 'км навколо центру Галактики', digits=10)
    turn = lambda q: 230.0 * _lab(q).get('turn', 1.0 if q > 38 else 0.0)
    al = _fade(t, 34.7, 39.0)
    if al > 0:
        odometer(img, turn(t - dt * 0.6), turn(t), 330, H_, 96, al, 3)
        _text(img, (540, 428), 'мільйонів років', small, GREY, alpha=al)
    # the ledger
    rows = [('обертання Землі', '9,4 млн км'), ('навколо Сонця', '939 млн км'), ('навколо центру Галактики', '7,3 млрд км')]
    fl, fv = f('Commissioner.ttf', 38, 500), f('Commissioner.ttf', 40, 700)
    for i, (a, b) in enumerate(rows):
        al = _fade(t, 41.45 + i * 0.42, 44.55, 0.3)
        if al > 0:
            y = 318 + i * 68; dx = int(26 * (1 - _sm((t - 41.45 - i * 0.42) / 0.4)))
            _text(img, (150 - dx, y), a, fl, (232, 236, 245), 'lm', al, blur=6); _text(img, (930 + dx, y), b, fv, SUN_C, 'rm', al, blur=6)
    al = _fade(t, 42.9, 44.55, 0.3)
    if al > 0: _text(img, (540, 318 + 3 * 68 + 8), '+ рух самої Галактики', fv, SUN_C, alpha=al, blur=6)
    # all the motions together
    al = _fade(t, 44.75, 47.2)
    if al > 0:
        odometer(img, 370 * _sm((t - dt - 44.7) / 0.9), 370 * _sm((t - 44.7) / 0.9), 330, H_, 118, al, 3)
        _text(img, (540, 442), 'км/с — усі рухи разом', small, GREY, alpha=al)
        _text(img, (540, 488), 'відносно реліктового випромінювання', f('Commissioner.ttf', 28, 500), (170, 180, 200), alpha=al)
    odo(lambda q: KM_ALL * (1 - (1 - min(1.0, max(0.0, (q - 47.3) / 1.35))) ** 3), 47.3, 49.75, 'км за 2026 рік', digits=11)
    # the place
    al = _fade(t, 49.95, 52.85)
    if al > 0: _text(img, (540, 590), '1 січня 2026', f('Unbounded.ttf', 58, 600), SUN_C, alpha=al); _text(img, (540, 668), '00:00', f('Unbounded.ttf', 42, 500), GREY, alpha=al)
    x = max(0.0, _lab(t).get('x', 0.0)); x0 = max(0.0, _lab(t - dt).get('x', 0.0))
    al = _fade(t, 53.25, 57.55)
    if al > 0:
        odometer(img, min(KM_ALL, x0 * 6371), min(KM_ALL, x * 6371), 600, H_, 84, al)
        _text(img, (540, 692), 'км звідси до Землі', small, GREY, alpha=al)
        P = _lab(t).get('place')
        if P:
            a2 = _fade(t, 53.7, 57.4, 0.6); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            r = 9 + 34 * _sm((t - 53.7) / 0.8); pul = 0.75 + 0.25 * math.sin((t - 53.7) * 3.2)
            d.ellipse((P[0] - r, P[1] - r, P[0] + r, P[1] + r), outline=SUN_C + (int(200 * a2 * pul),), width=3); d.ellipse((P[0] - 4, P[1] - 4, P[0] + 4, P[1] + 4), fill=SUN_C + (int(255 * a2),))
            img.alpha_composite(lay)
            _text(img, (P[0], P[1] + 92), 'Тут ви зустріли 2026-й', H_['f_end2'], (255, 255, 255), alpha=a2)
    # names
    L = _lab(t)
    al = _fade(t, 25.4, 28.6)
    if al > 0 and 'earth' in L: _text(img, (min(980, max(100, L['earth'][0])), L['earth'][1] + (46 if L['earth'][1] < 1200 else -46)), 'Земля', f('Commissioner.ttf', 32, 600), (170, 210, 255), alpha=al)
    al = _fade(t, 29.9, 31.2) + _fade(t, 33.3, 34.9)
    if al > 0 and 'sun' in L: _text(img, (L['sun'][0], L['sun'][1] + 48), 'Сонце' if t < 32 else 'ми тут', f('Commissioner.ttf', 32, 600), (255, 226, 170), alpha=al)
    al = _fade(t, 39.6, 41.35)
    if al > 0 and 'gal' in L: _text(img, (540, 330), 'Чумацький Шлях', H_['f_name'], SUN_C, alpha=al)
