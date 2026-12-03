# «Найраніший захід» — captions and drawings over the frames (render.py writes screen positions to work/sunset/labels.json).
# Voice: one piece from 0.3 s (video = voice + 0.3). Phrase edges from the pauses (silencedetect). No caption runs across
# a cut (dissolves: 7.2–7.6 · 11.75–11.9 · 15.05–15.2 · 19.85–20.0 · 28.85–29.0 · 33.25–33.4 · 43.55–43.7 · 48.05–48.2 ·
# 54.05–54.2 · 75.05–75.2 · 80.25–80.4). Times of sunrise/sunset/noon: ephem for Kyiv (50.45 N, 30.52 E), UTC+2.
import json, math, os
import ephem
from PIL import Image, ImageDraw, ImageFilter

DURATION = 89.0
HOOK_SIZE = 64
HOOK_Y = 560
CAPTIONS = [
    (-1.0, 3.95, 'hook', 'Найраніше Сонце сідає\nНЕ в найкоротший день'),
    (4.15, 7.15, 'cap', 'Найкоротший день — 21 грудня'),
    (7.75, 11.45, 'cap', 'а найраніший захід —\n10–12 грудня'),
    (12.0, 14.95, 'cap', 'А найпізніше світає —\nна Новий рік'),
    (15.3, 16.75, 'hook', 'Як так?'),
    (16.85, 19.75, 'cap', 'Хіба в найкоротший день\nвечір не найраніший?'),
    (20.15, 23.95, 'cap', 'Полудень — коли Сонце\nстоїть найвище'),
    (24.3, 28.7, 'cap', 'У грудні він щодня зсувається\nпізніше — майже на 30 с'),
    (29.15, 32.6, 'cap', 'Сонячна доба зараз\n≈ 24 год + 30 с'),
    (33.5, 37.2, 'cap', 'На початку січня Земля\nнайближче до Сонця'),
    (37.4, 39.95, 'cap', 'і летить орбітою найшвидше'),
    (40.15, 43.45, 'cap', 'тож мусить довернутися трохи більше,\nщоб Сонце знову стало на південь'),
    (43.85, 47.9, 'cap', 'А нахил осі біля сонцестояння\nцей ефект посилює'),
    (48.35, 51.1, 'cap', 'Годинник рахує рівно 24 години'),
    (51.3, 54.0, 'cap', 'а Сонце щодня\nтрохи запізнюється'),
    (54.35, 58.35, 'cap', 'Тому і світанок, і захід\nсповзають на пізніше'),
    (58.75, 62.95, 'cap', 'До середини грудня день коротшає\nшвидше, ніж зсувається полудень'),
    (63.35, 65.25, 'cap', '— і вечори темнішають'),
    (65.45, 68.05, 'cap', 'А після 12 грудня\nпереважає зсув:'),
    (68.4, 71.65, 'cap', 'вечори світлішають,\nхоча день іще коротшає'),
    (72.05, 74.95, 'cap', 'Зате ранки темнішають\nаж до Нового року'),
    (75.35, 77.9, 'cap', 'Найтемніші вечори —\nвже за тиждень'),
    (78.2, 80.2, 'cap', 'А далі світла стане більше'),
    (80.75, 85.2, 'hook', 'Що вам важче:\nранні вечори\nчи темні ранки?'),
]
CREDITS = [(0.2, 7.2, 'Вигляд з орбіти — художня візуалізація · Сонце на 12.12.2026'),
           (7.6, 19.8, 'Сонце: розрахунок для Києва · пейзаж художній'),
           (20.1, 28.7, 'Полудень у Києві: розрахунок (ephem) · пейзаж художній'),
           (29.1, 47.9, 'Земля й Сонце збільшені; орбіта в масштабі'),
           (48.3, 53.9, 'Сонце о 12:00 за київським часом, 1–31 грудня'),
           (54.3, 74.9, 'Схід і захід Сонця в Києві, грудень 2026 — січень 2027'),
           (75.3, 80.2, 'Висота Сонця о 16:00 у Києві: розрахунок')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 29.4
SUBSCRIBE_Y = 300
END_CARD = 85.4
END_TITLE = 'Найраніший захід\nцього року — 12 грудня'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'sunset', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GOLD = (255, 205, 120)
ICE = (175, 205, 255)
WHITE = (255, 255, 255)
GREY = (200, 208, 224)
RED = (255, 120, 100)
MONTHS = {12: 'грудня', 1: 'січня', 2: 'лютого'}

# ---------------------------------------------------------------- the numbers (Kyiv)
def _obs():
    o = ephem.Observer(); o.lat, o.lon = '50.4501', '30.5234'; o.pressure = 0
    return o

def _local(d):
    return ephem.Date(d + 2 / 24.0).datetime()

_D = {}
def table():
    """[(date, sunrise, sunset, noon)] local datetimes, 1 Dec 2026 … 15 Jan 2027"""
    if 'rows' not in _D:
        o = _obs(); o.horizon = '-0:34'
        rows = []
        d0 = ephem.Date((2026, 12, 1, 0, 0, 0))
        for i in range(46):
            o.date = ephem.Date(d0 + i - 2 / 24.0)
            sr = o.next_rising(ephem.Sun(), use_center=False); ss = o.next_setting(ephem.Sun(), use_center=False)
            nn = o.next_transit(ephem.Sun())
            rows.append((_local(ephem.Date(d0 + i)), _local(sr), _local(ss), _local(nn)))
        _D['rows'] = rows
    return _D['rows']

def mins(dt): return dt.hour * 60 + dt.minute + dt.second / 60.0
def hm_round(dt):
    m = int(round(mins(dt)))
    return f'{m // 60}:{m % 60:02d}'

# ---------------------------------------------------------------- helpers
def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor, align='center', spacing=8)
    sh = sh.filter(ImageFilter.GaussianBlur(8)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=8)
    img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def _panel(img, box, alpha, r=36):
    """a dark glass panel: the frame blurred and dimmed under it"""
    if alpha <= 0: return
    x0, y0, x1, y1 = [int(v) for v in box]
    crop = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(14))
    dim = Image.new('RGBA', crop.size, (8, 10, 22, int(150 * alpha)))
    crop.alpha_composite(dim)
    m = Image.new('L', crop.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, crop.size[0] - 1, crop.size[1] - 1), radius=r, fill=int(255 * alpha))
    img.paste(crop, (x0, y0), m)
    ol = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ol).rounded_rectangle((x0, y0, x1, y1), radius=r, outline=(255, 255, 255, int(40 * alpha)), width=2)
    img.alpha_composite(ol)

def _clock(img, H_, t, txt, sub, a, y=330, col=SUN_C, big=96):
    if a <= 0: return
    f = H_['font']('Unbounded.ttf', big, 600); fs = H_['font']('Commissioner.ttf', 38, 600)
    _text(img, (540, y), txt, f, col, alpha=a)
    if sub: _text(img, (540, y + 82), sub, fs, GREY, alpha=a)

def _hm(m):
    m = int(round(m)) % 1440
    return f'{m // 60}:{m % 60:02d}'

def _kmin(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: return va + (vb - va) * (t - a) / (b - a)
    return keys[-1][1]

# ---------------------------------------------------------------- the drawing
def DRAW(img, t, H_):
    L = _lab(t)
    sh = L.get('shot')
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    f_lbl = H_['font']('Unbounded.ttf', 40, 600)

    # ---- the clock: SPACE + SET (12 Dec), RISE (31 Dec)
    a = (1.0 if t < 0.3 else _fade(t, 0.0, 11.6, 0.3)) if t < 11.8 else 0.0
    if a > 0:
        m = _kmin(t, [(0.0, 30.0), (7.6, 47.0), (10.75, 54.0), (11.9, 57.0)]) + 15 * 60
        set_ = t > 10.75
        _clock(img, H_, t, _hm(m), '12 грудня · захід Сонця' if set_ else '12 грудня', a, col=(255, 140, 90) if set_ else SUN_C)
    a = _fade(t, 12.0, 15.1, 0.3)
    if a > 0:
        m = _kmin(t, [(11.9, 51.0), (14.2, 58.5), (15.2, 61.0)]) + 7 * 60
        up = t > 14.2
        _clock(img, H_, t, _hm(m), '31 грудня · схід Сонця' if up else '31 грудня', a, col=(255, 200, 120) if up else ICE)

    # ---- the day bars: 12 Dec and 21 Dec (DUSK)
    a = _fade(t, 16.85, 19.85, 0.45)
    if a > 0:
        rows = table()
        _panel(img, (60, 700, 1020, 1170), a)
        x0, x1 = 120, 960
        def X(m): return x0 + (m - 7 * 60) / (10 * 60) * (x1 - x0)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for h in range(7, 18):
            d.line((X(h * 60), 1120, X(h * 60), 1132), fill=(255, 255, 255, int(120 * a)), width=2)
        img.alpha_composite(lay)
        for h in (8, 10, 12, 14, 16):
            _text(img, (X(h * 60), 1150), f'{h}:00', H_['font']('Commissioner.ttf', 24, 500), GREY, alpha=a * 0.8)
        for k_, (di, ytop, lab_) in enumerate(((11, 770, '12 грудня'), (20, 930, '21 грудня — найкоротший'))):
            r = rows[di]
            m0, m1 = mins(r[1]), mins(r[2])
            grow = max(0.0, min(1.0, (t - 17.0 - k_ * 0.5) / 0.8))
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.rounded_rectangle((X(m0), ytop + 50, X(m0) + (X(m1) - X(m0)) * grow, ytop + 106), radius=18,
                                fill=(255, 196, 110, int(235 * a)))
            img.alpha_composite(lay)
            _text(img, (540, ytop + 18), lab_, f_sm, WHITE, alpha=a)
            if grow > 0.95:
                _text(img, (X(m0) - 6, ytop + 78), hm_round(r[1]), f_sm, (40, 30, 20), anchor='lm', alpha=0)
                _text(img, ((X(m0) + X(m1)) / 2, ytop + 78), f'{int(round(m1 - m0)) // 60} год {int(round(m1 - m0)) % 60:02d} хв', f_sm, (50, 32, 10), alpha=a)
                _text(img, (X(m0) - 10, ytop + 78), hm_round(r[1]), f_sm, GREY, anchor='rm', alpha=a)
                hl = k_ == 1 and t > 18.4
                _text(img, (X(m1) + 10, ytop + 78), hm_round(r[2]), f_sm, (255, 150, 110) if hl else GREY, anchor='lm', alpha=a)
        if t > 18.4:
            _text(img, (870, 1060), 'захід пізніше!', f_sm, (255, 150, 110), alpha=a * min(1.0, (t - 18.4) / 0.4))

    # ---- NOON: the meridian, the noon time of each day
    if sh in ('noon', 'strobe') and L.get('meridian'):
        x0_, y0_, x1_, y1_ = L['meridian']
        a = _fade(t, 20.1, 28.9, 0.5) if sh == 'noon' else _fade(t, 48.2, 54.1, 0.4)
        if a > 0:
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            n = 60
            for i in range(n):
                if i % 2: continue
                u0, u1 = i / n, (i + 1) / n
                yy0 = y0_ + (min(y1_, 0) - y0_) * u0; yy1 = y0_ + (min(y1_, 0) - y0_) * u1
                d.line((x0_, yy0, x0_, yy1), fill=(255, 255, 255, int(150 * a)), width=3)
            img.alpha_composite(lay)
            _text(img, (x0_, y0_ - 40), 'південь', f_sm, WHITE, alpha=a * 0.9)
        day = int(L.get('day', 1))
        if sh == 'noon':
            r = table()[day - 1]
            _clock(img, H_, t, r[3].strftime('%-H:%M:%S'), f'{day} грудня · полудень', a, big=88)
        else:
            _clock(img, H_, t, '12:00:00', f'{day} грудня', a, big=88)
            # the Sun at 12:00 on the days so far
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            g = L.get('ghosts', [])
            for gx, gy, gd in g[:-1]:
                d.ellipse((gx - 13, gy - 13, gx + 13, gy + 13), outline=(255, 220, 150, int(170 * a)), width=3)
            img.alpha_composite(lay)
            for gx, gy, gd in g:
                if int(gd) in (1, 12, 21) or gd == g[-1][2]:
                    _text(img, (gx + 34, gy - 30), f'{int(gd)}.12', H_['font']('Commissioner.ttf', 26, 600), GOLD, alpha=a * 0.9)

    # ---- SDAY: Kyiv on the turning Earth, the direction to the Sun
    if sh == 'sday' and L.get('kyiv'):
        a = _fade(t, 29.1, 33.3, 0.4)
        x, y, vis = L['kyiv']
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.ellipse((x - 11, y - 11, x + 11, y + 11), outline=(255, 210, 120, int(255 * a)), width=4)
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 210, 120, int(255 * a)))
        if L.get('sundir'):
            sx, sy = L['sundir']
            d.line((x, y, sx, sy), fill=(255, 220, 140, int(120 * a)), width=3)
        img.alpha_composite(lay)
        _text(img, (x, y - 42), 'Київ', f_sm, WHITE, alpha=a)
        noon = L.get('noon', 0.0)
        if noon > 0.99:
            _text(img, (x, y + 46), 'полудень', f_sm, GOLD, alpha=a * min(1.0, (noon - 0.99) / 0.005))

    # ---- ORBIT: the closest point, the farthest, the speed
    if sh == 'orbit':
        a = _fade(t, 34.0, 43.6, 0.5)
        if L.get('peri'):
            x, y = L['peri']
            _text(img, (min(900, max(180, x)), y - 70), '3 січня · 147 млн км', f_sm, GOLD, alpha=a)
        if L.get('jul'):
            x, y = L['jul'][:2]
            _text(img, (min(900, max(180, x)), y + 70), 'липень · 152 млн км', f_sm, ICE, alpha=a * 0.9)
        if L.get('earth') and t > 37.3:
            x, y = L['earth'][:2]
            dd = L.get('day', 0)
            near = math.cos((dd - 3.0) / 365.25 * 2 * math.pi)
            v = 29.78 * (1 + 0.0167 * near)
            _text(img, (min(930, max(150, x)), y + 64), f'{v:.1f} км/с'.replace('.', ','), f_sm, WHITE, alpha=_fade(t, 37.4, 43.6, 0.4))

    # ---- AXIS: the angle
    if sh == 'axis' and L.get('angle'):
        a = _fade(t, 44.4, 48.0, 0.4)
        x, y = L['angle']
        _text(img, (x + 60, y - 10), '23,4°', f_lbl, GOLD, alpha=a)

    # ---- GRAPH: sunsets and sunrises, 1 Dec … 15 Jan
    a = _fade(t, 54.35, 75.0, 0.5)
    if a > 0:
        graph(img, t, a, H_)

    # ---- LATER: 16:00 every day, the Sun higher and higher
    if sh == 'later':
        a = _fade(t, 75.3, 80.3, 0.35)
        dd = int(L.get('day', 0))
        dt = ephem.Date(ephem.Date((2026, 12, 12, 0, 0, 0)) + dd).datetime()
        _clock(img, H_, t, '16:00', f'{dt.day} {MONTHS[dt.month]}', a)

    # ---- ASK: the two halves
    if sh == 'ask':
        a = _fade(t, 81.0, 85.3, 0.4)
        f_big = H_['font']('Unbounded.ttf', 44, 600)
        _text(img, (270, 1180), 'вечір\n16:10', f_big, GOLD, alpha=a)
        _text(img, (810, 1180), 'ранок\n7:30', f_big, ICE, alpha=a)

def graph(img, t, a, H_):
    rows = table()
    _panel(img, (50, 400, 1030, 1290), a)
    f_t = H_['font']('Unbounded.ttf', 34, 600)
    f_s = H_['font']('Commissioner.ttf', 26, 600)
    f_v = H_['font']('Commissioner.ttf', 30, 700)
    X0, X1 = 130, 980
    n = len(rows)
    def X(i): return X0 + (X1 - X0) * i / (n - 1)
    # two charts: sunset (15:50…16:25) and sunrise (7:34…8:01); later = higher
    charts = [('ЗАХІД СОНЦЯ', 2, 15 * 60 + 50, 16 * 60 + 25, 500, 800, (255, 170, 100)),
              ('СВІТАНОК', 1, 7 * 60 + 34, 8 * 60 + 1, 920, 1200, (150, 200, 255))]
    draw_k = max(0.0, min(1.0, (t - 54.6) / 2.6))           # the curves draw themselves
    i21 = 20; i12 = 11; i31 = 30
    for title, col_i, lo, hi, ytop, ybot, col in charts:
        def Y(m): return ybot - (m - lo) / (hi - lo) * (ybot - ytop)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        # grid: every 10 minutes
        m = (lo // 10 + 1) * 10
        while m < hi:
            d.line((X0, Y(m), X1, Y(m)), fill=(255, 255, 255, int(35 * a)), width=1)
            m += 10
        # the shortest day
        d.line((X(i21), ytop - 10, X(i21), ybot + 10), fill=(255, 255, 255, int(90 * a)), width=2)
        pts = [(X(i), Y(mins(r[col_i]))) for i, r in enumerate(rows)]
        k = max(2, int(draw_k * n))
        d.line(pts[:k], fill=col + (int(255 * a),), width=6, joint='curve')
        img.alpha_composite(lay)
        _text(img, (X0 - 6, ytop - 46), title, f_t, col, anchor='lm', alpha=a)
        for m in range((lo // 10 + 1) * 10, hi, 10):
            _text(img, (X0 - 14, Y(m)), _hm(m), f_s, GREY, anchor='rm', alpha=a * 0.75)
    # dates under the lower chart
    for i, lab_ in ((0, '1.12'), (11, '12.12'), (20, '21.12'), (30, '31.12'), (45, '15.01')):
        _text(img, (X(i), 1235), lab_, f_s, GREY, alpha=a * 0.85)
    if t > 57.0:
        _text(img, (X(i21), 870), 'найкоротший день', f_s, WHITE, alpha=a * min(1.0, (t - 57.0) / 0.5) * 0.85)
    # the story: evenings darker → the earliest sunset → lighter; mornings darker → the latest sunrise
    lo, hi, ytop, ybot = 15 * 60 + 50, 16 * 60 + 25, 500, 800
    def Ys(m): return ybot - (m - lo) / (hi - lo) * (ybot - ytop)
    lo2, hi2, ytop2, ybot2 = 7 * 60 + 34, 8 * 60 + 1, 920, 1200
    def Yr(m): return ybot2 - (m - lo2) / (hi2 - lo2) * (ybot2 - ytop2)
    def hl(i0, i1, Yf, col_i, col, alpha):
        if alpha <= 0: return
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        pts = [(X(i), Yf(mins(rows[i][col_i]))) for i in range(i0, i1 + 1)]
        d.line(pts, fill=col + (int(110 * alpha),), width=22, joint='curve')
        img.alpha_composite(lay)
    hl(0, i12, Ys, 2, (255, 120, 80), _fade(t, 58.8, 65.3, 0.5))
    hl(i12, 45, Ys, 2, (255, 230, 140), _fade(t, 68.4, 71.7, 0.5))
    hl(0, i31, Yr, 1, (120, 160, 255), _fade(t, 72.0, 75.0, 0.5))
    def dot(x, y, col, txt, al, above=True):
        if al <= 0: return
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=col + (int(255 * al),), outline=(255, 255, 255, int(255 * al)), width=4)
        img.alpha_composite(lay)
        _text(img, (x, y + (-44 if above else 44)), txt, f_v, WHITE, alpha=al)
    r12 = rows[i12]
    dot(X(i12), Ys(mins(r12[2])), (255, 140, 90), f'12.12 · {hm_round(r12[2])}', _fade(t, 63.4, 75.0, 0.4), above=False)
    r31 = rows[i31]
    dot(X(i31), Yr(mins(r31[1])), (140, 180, 255), f'31.12 · {hm_round(r31[1])}', _fade(t, 72.2, 75.0, 0.4), above=True)
