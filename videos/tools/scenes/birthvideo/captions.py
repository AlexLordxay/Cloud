# «Твій політ до народження» — написи. Години біля планет — справжні: стільки світло летить звідти до Землі того дня.
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'birthvideo', 'lab'); CFG = json.load(open(os.path.join(HERE, 'config.json')))
import astronomy as A
_T = A.Time.Make(*CFG['utc']); _q = lambda b: (lambda v: math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2) * 499.004784)(A.GeoVector(getattr(A.Body, b), _T, False)); SEC = {b: _q(b) for b in ('Neptune', 'Saturn', 'Jupiter', 'Mars', 'Moon')}; _b = (CFG['utc'][3] + CFG['tz_h']) * 3600 + CFG['utc'][4] * 60
def hm(s): s = (_b - s) % 86400; return f'{int(s // 3600):02d}:{int(s // 60 % 60):02d}'
def dur(s): m = int(s / 60 + .5); return f'{s:.1f}'.replace('.', ',') + ' секунди' if s < 60 else (f'{m // 60} год ' if m >= 60 else '') + f'{m % 60} хв'
BORN = hm(0); DURATION = 76.0; HOOK_SIZE = 66; HOOK_Y = 1610; CITY5 = dict(Чернівці='Чернівцями').get(CFG['city'], 'містом')
CAPTIONS = [(-1.0, 1.95, 'hook', 'Це — ти'), (2.1, 4.30, 'hook', 'За кілька годин\nдо народження'),
    (5.0, 10.6, 1690, 'Того дня планети\nстояли саме так'), (15.3, 18.3, 1690, 'І крізь них летіло\nтвоє світло'),
    (20.25, 23.4, 1560, 'Повз синій Нептун'), (24.95, 27.0, 1600, 'Понад кільцями Сатурна,'), (27.1, 30.2, 1600, 'де кожна крижинка\nна мить ставала золотою'),
    (32.0, 35.4, 1560, 'Повз Юпітер —\nнайбільшу з планет'), (37.0, 38.5, 1560, 'Повз червоний Марс'), (38.65, 40.8, 1560, 'Уже зовсім близько'),
    (42.2, 45.2, 1600, 'Останній поворот — Місяць'), (47.0, 49.85, 1560, 'Кінцева зупинка:\nпланета Земля'),
    (54.05, 57.75, 1690, f'Опівдні над {CITY5}\nстояли саме ці зорі'), (57.9, 60.45, 1690, 'Просто їх ховало\nденне світло'),
    (61.65, 64.2, 1590, f'Рівно о {BORN}\nв одному вікні'), (64.35, 67.2, 1590, 'засвітилося світло')]
NAMES = []; SUBS = []; CUTS = []; FADE_IN = 0; CAP_FADE = .3; END_CARD = 999; END_TITLE = ''; END_LINK = ''
ST = [(20.0, 24.0, 'Neptune', 'Нептун'), (24.8, 30.8, 'Saturn', 'Сатурн'), (31.6, 36.0, 'Jupiter', 'Юпітер'), (36.8, 41.0, 'Mars', 'Марс'), (41.8, 45.8, 'Moon', 'Місяць')]
UK = dict(Mercury='Меркурій', Venus='Венера', Earth='Земля', Mars='Марс', Jupiter='Юпітер', Saturn='Сатурн', Uranus='Уран', Neptune='Нептун')
CREDITS = [(5.2, 9.2, '3D-візуалізація · напрямки на планети — розрахунок, розміри й відстані умовні'), (20.2, 23.8, 'Час — за швидкістю світла: рівно стільки воно летить звідси до Землі'), (42.0, 45.7, 'Рельєф Місяця: NASA/LRO'), (47.0, 51.9, 'Земля: NASA Blue Marble · зима — візуалізація'), (55.2, 59.6, 'Небо — розрахунок на ту мить · місто умовне · зорі: NASA/GSFC SVS')]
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
    al = _f(t, 11.6, 19.2, .7); B(img, CFG['date'], _F['d'], 330, al, fill=GOLD)
    if 4.3 < t < 19.6:      # проліт системою: назви біля планет
        fd = L.get('fade', 1.0) * _f(t, 4.5, 19.3, .5)
        for n, u in list(UK.items()) + [('Sun', 'Сонце')]:
            q = L.get('m_' + n)
            if not q: continue
            x, y, r = q[:3]; fv = q[3] if len(q) > 3 else 1.0
            if n == 'Sun': fv *= max(0, min(1, (r - 110) / 40))
            g = _f(r, 45, 1e9, 75); sz = int(round(30 + 16 * g)); ly = y + r + 28 + 16 * g; hw = 62 + 28 * g; _F.setdefault(sz, C['font']('Commissioner.ttf', sz, int(600 + 100 * g))); ins = min(max(0, min(1, (x - hw + 10) / 40)), max(0, min(1, (1080 - hw - x + 10) / 40))); k = fd * fv * ins * max(0, min(1, (1610 - ly) / 60)) * max(0, min(1, (r - 7) / 5))
            for q2, v2 in L.items():      # підпис не лягає на інше тіло
                if q2[:2] == 'm_' and q2 != 'm_' + n: k *= max(0, min(1, (math.hypot(x - v2[0], ly - v2[1]) - v2[2] - 6) / 26))
            tag(img, _F[sz], x, ly, u, k, (170, 215, 255) if n == 'Earth' else (255, 240, 214))
    for a, b, n, u in ST: al = _f(t, a, b); B(img, hm(SEC[n]), C['f_tick'], 330, al, fill=GOLD); B(img, u, _F['n'], 428, al); B(img, f'світлу до Землі — {dur(SEC[n])}', _F['q'], 488, al, fill=GREY)
    if 'city' in L: x, y = L['city']; tag(img, _F['c'], x + 34, y - 36, CFG['city'], _f(t, 48.6, 52.4), (255, 226, 170), 'lm')
    al = _f(t, 50.0, 52.3); B(img, 'Чернівці вже чекають на тебе' if CFG['city'] == 'Чернівці' else CFG['city'], C['f_cap'], 1560, al)
    if 53.3 < t < 60.9:      # зорі над містом
        al = _f(t, 53.7, 60.4, .6); B(img, BORN, C['f_tick'], 330, al, fill=GOLD); B(img, 'Небо над Чернівцями' if CFG['city'] == 'Чернівці' else 'Небо над містом', _F['n'], 432, al); k2 = _f(t, 55.0, 59.9, .5); B(img, 'без денного світла', _F['q'], 492, k2, fill=GREY)
        for q, v in L.items():
            if q[:2] == 'p_' and q[2:] not in ('Уран', 'Нептун'): tag(img, _F['s'], min(max(v[0], 100), 960), v[1] + 70, q[2:], v[2] * k2, (255, 240, 214))
            if q[:2] == 'c_' and 60 < v[0] < 1020 and v[1] > 600: tag(img, _F['s'], v[0] - 40, v[1] + 205, q[2:], v[2] * k2, (150, 200, 255))
    if t > 61.0: al = _f(t, 61.1, 90, .7); B(img, BORN, C['f_tick'], 330, al, fill=GOLD); B(img, f"{CFG['date']} · {CFG['city']}", _F['n'], 432, al)
    if t > 68.8: B(img, 'І у Всесвіті стало', _F['e'], 1480, _f(t, 69.0, 90, .8), spacing=20); B(img, 'на одну прекрасну\nлюдину більше', _F['e'], 1608, _f(t, 70.5, 90, .9), spacing=24)
