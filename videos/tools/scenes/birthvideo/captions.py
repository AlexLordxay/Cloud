# «Твій політ до народження» — написи. Години біля планет — справжні: стільки світло летить звідти до Землі того дня.
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'birthvideo', 'lab'); CFG = json.load(open(os.path.join(HERE, 'config.json')))
import astronomy as A
_T = A.Time.Make(*CFG['utc']); _q = lambda b: (lambda v: math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2) * 499.004784)(A.GeoVector(getattr(A.Body, b), _T, False)); SEC = {b: _q(b) for b in ('Neptune', 'Saturn', 'Jupiter', 'Mars', 'Moon')}; _b = (CFG['utc'][3] + CFG['tz_h']) * 3600 + CFG['utc'][4] * 60
def hm(s): s = (_b - s) % 86400; return f'{int(s // 3600):02d}:{int(s // 60 % 60):02d}'
def dur(s): m = int(s / 60 + .5); return f'{s:.1f}'.replace('.', ',') + ' секунди' if s < 60 else (f'{m // 60} год ' if m >= 60 else '') + f'{m % 60} хв'
BORN = hm(0); DURATION = 62.0; HOOK_SIZE = 66; HOOK_Y = 1610
CAPTIONS = [(-1.0, 1.95, 'hook', 'Це — ти'), (2.1, 4.35, 'hook', 'За кілька годин\nдо народження'),
    (5.0, 10.6, 1560, 'Того дня планети\nстояли саме так'), (10.85, 13.3, 1560, 'І крізь них летіло\nтвоє світло'),
    (14.25, 17.4, 1560, 'Повз синій Нептун'), (18.95, 21.0, 1600, 'Понад кільцями Сатурна,'), (21.1, 24.2, 1600, 'де кожна крижинка\nна мить ставала золотою'),
    (26.0, 29.4, 1560, 'Повз Юпітер —\nнайбільшу з планет'), (31.0, 32.5, 1560, 'Повз червоний Марс'), (32.65, 34.8, 1560, 'Уже зовсім близько'),
    (36.2, 39.2, 1600, 'Останній поворот — Місяць'), (41.0, 43.85, 1560, 'Кінцева зупинка:\nпланета Земля'), (47.65, 50.2, 1590, f'Рівно о {BORN}\nв одному вікні'), (50.35, 53.2, 1590, 'засвітилося світло')]
NAMES = []; SUBS = []; CUTS = []; FADE_IN = 0; CAP_FADE = .3; END_CARD = 999; END_TITLE = ''; END_LINK = ''
ST = [(14.0, 18.0, 'Neptune', 'Нептун'), (18.8, 24.8, 'Saturn', 'Сатурн'), (25.6, 30.0, 'Jupiter', 'Юпітер'), (30.8, 35.0, 'Mars', 'Марс'), (35.8, 39.8, 'Moon', 'Місяць')]
UK = dict(Mercury='Меркурій', Venus='Венера', Earth='Земля', Mars='Марс', Jupiter='Юпітер', Saturn='Сатурн', Uranus='Уран', Neptune='Нептун')
CREDITS = [(4.9, 9.4, '3D-візуалізація · напрямки на планети — розрахунок, розміри й відстані умовні'), (14.2, 17.8, 'Час — за швидкістю світла: рівно стільки воно летить звідси до Землі'), (36.0, 39.7, 'Рельєф Місяця: NASA/LRO'), (41.0, 45.9, 'Земля: NASA Black Marble')]
GOLD = (243, 185, 100); GREY = (218, 224, 236)
def _f(t, a, b, d=.4): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def tag(img, f, x, y, s, al, fill=(255, 255, 255), anchor='mm'):
    if al <= 0 or not -80 < x < 1160: return
    for bl, col in ((6, (0, 0, 0, int(225 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=f, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
_F = {}
def DRAW(img, t, C):
    if not _F: _F.update(s=C['font']('Commissioner.ttf', 30, 600), c=C['font']('Commissioner.ttf', 46, 700), n=C['font']('Commissioner.ttf', 50, 700), q=C['font']('Commissioner.ttf', 33, 500), d=C['font']('Unbounded.ttf', 78, 600), e=C['font']('Unbounded.ttf', 58, 600))
    L = _lab(t); B = C['draw_block']
    al = _f(t, 5.0, 13.2); B(img, CFG['date'], _F['d'], 330, al, fill=GOLD)
    if 6.0 < t < 13.4:
        for n, u in UK.items():
            q = L.get('m_' + n)
            if q: x, y, r = q; up = n in ('Neptune', 'Mercury'); k = _f(t, 6.2, 13.1, .6) * max(0, min(1, (110 - r) / 40)); tag(img, _F['s'], x + (62 if n == 'Uranus' else 0), y + (-r - 24 if up else r + 26), u, k, (170, 215, 255) if n == 'Earth' else (255, 255, 255))
    for a, b, n, u in ST: al = _f(t, a, b); B(img, hm(SEC[n]), C['f_tick'], 330, al, fill=GOLD); B(img, u, _F['n'], 428, al); B(img, f'світлу до Землі — {dur(SEC[n])}', _F['q'], 488, al, fill=GREY)
    if 'city' in L: x, y = L['city']; tag(img, _F['c'], x + 34, y - 36, CFG['city'], _f(t, 42.6, 46.5), (255, 226, 170), 'lm')
    al = _f(t, 44.0, 46.4); B(img, 'Чернівці вже чекають на тебе' if CFG['city'] == 'Чернівці' else CFG['city'], C['f_cap'], 1560, al)
    if t > 47.0: al = _f(t, 47.1, 70, .7); B(img, BORN, C['f_tick'], 330, al, fill=GOLD); B(img, f"{CFG['date']} · {CFG['city']}", _F['n'], 432, al)
    if t > 54.8: B(img, 'І у Всесвіті стало', _F['e'], 1480, _f(t, 55.0, 70, .8), spacing=20); B(img, 'на одну прекрасну\nлюдину більше', _F['e'], 1608, _f(t, 56.5, 70, .9), spacing=24)
