# «Збіг Сонця й Місяця» — титри (час — на шкалі відео; голос voice_raw.mp3, запитання на 0,4 с пізніше)
import json, os, math, types
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'samesize', 'lab')
DURATION = 55.8; HOOK_SIZE = 60; HOOK_Y = 335; FADE_IN = 0; CAP_FADE = .28
CAPTIONS = [
    (.12, 3.7, 'hook', 'Збіг, у який\nважко повірити'), (4.05, 6.55, 1590, 'Сонце ширше за Місяць'), (6.62, 7.7, 1590, 'у 400 разів'),
    (7.95, 9.35, 1590, 'Але й далі від нас —'), (9.48, 11.5, 1590, 'приблизно в 400 разів'), (11.68, 14.08, 1590, 'Тому на небі вони майже однакові,'), (14.18, 17.0, 1590, 'і Місяць може закрити\nСонце цілком'),
    (17.4, 18.8, 1590, 'А в інших світах?'), (19.05, 21.7, 1590, 'На Марсі супутник Фобос замалий:'), (21.82, 24.35, 1590, 'він лише вигризає шматок Сонця'),
    (24.7, 26.7, 1590, 'Біля Сатурна є Пандора,'), (26.78, 28.25, 1590, 'якраз за розміром,'), (28.36, 30.25, 1590, 'але схожа на картоплину'),
    (30.58, 32.25, 1590, 'Та й наш збіг не вічний'), (32.45, 36.4, 1590, 'Щороку Місяць віддаляється\nмайже на 4 сантиметри'), (36.7, 39.3, 1590, 'Приблизно за 600 мільйонів років'), (39.55, 41.5, 1590, 'повних затемнень уже не буде'),
    (41.86, 44.55, 1590, 'А найближче повне —\nзовсім скоро:'), (44.7, 47.65, 1590, '2 серпня 2027 року'),
]
NAMES = []; SUBS = []; CUTS = []; QUESTION = (48.55, 51.35, 'Хто з вас уже бачив\nзатемнення Сонця?')
HD = [(20.9, 24.25, 'Фобос', 'силует — зі справжнього знімка марсохода'), (24.85, 26.6, 'Пандора', 'супутник Сатурна, до 104 км завдовжки'), (27.0, 28.25, 'Майже однакові', 'Сонце й Пандора з верхівок хмар Сатурна'), (32.7, 36.3, '+3,8 см за рік', 'приблизно так само ростуть нігті'), (44.75, 47.6, 'Тінь над Африкою', 'в Україні затемнення буде частковим')]
NOTES = [(4.3, 7.6, 'Ілюстрація: 400 Місяців у ряд, масштаб справжній'), (8.0, 11.5, 'Політ у справжньому масштабі, прискорено'), (12.0, 17.0, '3D-візуалізація, вигляд з орбіти · корона — зі справжнього знімка\nNASA / Aubrey Gemignani, 21.08.2017'), (17.4, 19.2, 'Справжня панорама Марса: Perseverance · NASA/JPL-Caltech/ASU/MSSS'),
           (20.2, 24.3, 'Силует Фобоса й плями — знімок Perseverance, 2.04.2022, крізь фільтр\nNASA/JPL-Caltech/ASU/MSSS/SSI · рух відтворено'), (24.8, 30.2, '3D-візуалізація · розміри справжні, форма — за знімками «Кассіні» (NASA)'), (30.7, 36.3, '3D за справжнім рельєфом Місяця (LOLA, NASA)'), (37.0, 41.4, 'Ілюстрація: розміри пораховано'), (42.0, 47.6, 'Шлях і час тіні — розрахунок · поверхня: NASA Blue Marble · хмари умовні'), (50.6, 52.6, 'Тарифа, Іспанія, 2.08.2027, 10:47 за місцевим часом · небо — розрахунок')]
CREDITS = []; LOGO_OFF = [(47.75, 60)]; BRIGHT = [(4.2, 6.6, 1.0), (17.2, 19.1, .55), (30.5, 36.4, .75), (41.9, 47.7, 1.0)]   # де низ кадру світлий: затемнення під підписами
SUBSCRIBE_AT = 38.9; SUBSCRIBE_Y = 1330
END_CARD = 51.75; END_TITLE = 'Нам пощастило\nз Місяцем'; NEXT_TEASE = 'Покажіть це друзям'
GOLD = (243, 185, 100); GREY = (216, 222, 234); WHITE = (255, 255, 255)
def _f(t, a, b, d=.32): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def _txt(img, x, y, s, font, fill, al, anchor='mm'):
    if al <= 0 or not -80 < x < 1160 or not 0 < y < 1920: return
    for bl, col in ((12, (0, 0, 0, int(210 * al))), (3, (0, 0, 0, int(190 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=font, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def DRAW(img, t, C):
    B = C['draw_block']; L = _lab(t)
    k = max([_f(t, a, b, .5) * g for a, b, g in BRIGHT] + [0])
    if k > 0: import numpy as np; y = np.arange(1920) / 1920.0; m = np.clip((y - .78) / .2, 0, 1) ** 1.3 * .62 + np.clip((.13 - y) / .13, 0, 1) * .42; img.alpha_composite(Image.merge('RGBA', [Image.new('L', img.size, v) for v in (14, 9, 5)] + [Image.fromarray(np.repeat((m * k * 255).astype(np.uint8)[:, None], img.size[0], 1))]))
    for a, b, s in NOTES: al = _f(t, a, b, .5); B(img, s, C['f_small'], 1830, al * .92, fill=(214, 220, 232))
    al = _f(t, 6.55, 7.65); B(img, '× 400', C['f_name'], 330, al, fill=WHITE); B(img, 'стільки Місяців поперек Сонця', C['f_end3'], 412, al, fill=WHITE)
    for a, b, m, s in HD: al = _f(t, a, b); B(img, m, C['f_name'], 330, al, fill=GOLD); B(img, s, C['f_end3'], 412, al, fill=GREY)
    al = _f(t, 8.95, 11.55)      # політ: у скільки разів далі, ніж Місяць
    if al > 0 and 'mult' in L: n = max(1, min(389, int(round(L['mult'])))); B(img, f'× {n}', C['f_tick'], 330, al, fill=GOLD); B(img, 'Місяць — 384 тис. км' if L['mult'] < 1.9 else 'у стільки разів далі, ніж Місяць', C['f_end3'], 425, al, fill=GREY)
    al = _f(t, 12.15, 13.95)
    if al > 0 and 'sun' in L and 'moon' in L: s, m = L['sun'], L['moon']; _txt(img, s[0] + 70, s[1] - s[2] - 62, 'Сонце 0,53°', C['f_cap'], WHITE, al); _txt(img, m[0] - 70, m[1] + m[2] + 66, 'Місяць 0,52°', C['f_cap'], WHITE, al)
    al = _f(t, 37.0, 41.4, .4)
    if al > 0 and 'my' in L: n = int(round(min(600, L['my']) / 5) * 5); B(img, 'Сьогодні' if n < 5 else f'+{n} млн років', C['f_name'], 330, al, fill=GOLD); B(img, 'Місяць іще закриває Сонце цілком' if L['my'] < 598 else 'лишається тільки сонячне кільце', C['f_end3'], 412, al, fill=GREY)
    if 'venus' in L: al = _f(t, 50.4, 52.0); _txt(img, L['venus'][0] + 26, L['venus'][1], 'Венера', C['f_end3'], WHITE, al, 'lm')
    a, b, s = QUESTION; al = _f(t, a, b, .35); al > 0 and B(img, s, C['hook_font'](types.SimpleNamespace(HOOK_SIZE=60)), 900, al, spacing=18)
