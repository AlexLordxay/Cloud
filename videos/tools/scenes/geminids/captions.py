# «Гемініди» — captions and drawings over the frames (render.py writes screen positions to work/geminids/labels.json).
# Voice (scene.json parts): video time = the read's own time; the closing question moved to start at ~82.9 s.
# Phrase times measured on the voice (pauses + syllable peaks). No caption runs across a cut
# (7.3 · 12.6 · 16.05 · 21.4 · 27.55 · 30.05 · 37.8 · 48.0 · 56.1 · 58.9 · 64.7 · 75.7 · 81.2).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 89.0
HOOK_SIZE = 66
HOOK_Y = 292
CAPTIONS = [
    (-1.0, 5.05, 'hook', 'У ніч на 14 грудня —\nсотні падаючих зірок'),
    (5.2, 7.15, 'hook', 'Найкращий зорепад року'),
    (7.5, 8.85, 'cap', 'Це Гемініди'),
    (9.05, 12.4, 'cap', 'до 120 метеорів за годину\nу темному небі'),
    (12.95, 15.88, 310, 'Але їх породжує не комета,\nяк інші зорепади'),
    (16.25, 19.3, 1700, 'а кам’яна брила\nзавширшки майже 6 км'),
    (21.6, 24.2, 1700, 'Він підлітає до Сонця\nближче, ніж Меркурій'),
    (24.35, 27.35, 1700, 'і розжарюється до 750 °C'),
    (27.8, 29.9, 330, 'Розжарений камінь тріскається'),
    (30.3, 34.65, 1700, 'Колись Фаетон розсипав уздовж\nсвоєї орбіти цілу річку пилу'),
    (35.1, 37.62, 1700, 'Щогрудня Земля\nпролітає крізь неї'),
    (38.05, 41.55, 330, 'Порошинки, не більші за піщинку,\nвлітають у повітря'),
    (41.65, 44.5, 330, 'зі швидкістю 35 км/с'),
    (44.75, 47.78, 330, 'і спалахують на висоті\nблизько 100 км'),
    (48.3, 52.3, 1720, 'Найдивніше: сьогодні Фаетон\nмайже не викидає пилу'),
    (52.75, 55.9, 1720, 'Звідки взялося стільки пилу —\nдосі загадка'),
    (56.3, 58.65, 470, 'Розгадати її має\nяпонський зонд'),
    (59.2, 61.75, 'cap', 'А цього року небо буде ідеальне:'),
    (62.2, 64.55, 'cap', 'тонкий Місяць зайде ще ввечері'),
    (64.95, 67.98, 'cap', 'Дивіться в ніч\nз 13 на 14 грудня'),
    (68.2, 70.12, 'cap', 'найкраще — після опівночі'),
    (70.5, 72.4, 'cap', 'Метеори летітимуть звідусіль'),
    (72.55, 75.55, 'cap', 'а їхні сліди сходяться\nв сузір’ї Близнят'),
    (75.9, 77.9, 'cap', 'Виїдьте подалі від міських вогнів'),
    (78.0, 81.05, 'cap', 'і дайте очам 20 хвилин\nзвикнути до темряви'),
    (82.9, 84.75, 'hook', 'Скільки метеорів\nти побачиш?'),
]
CREDITS = [(0.2, 12.4, 'Художня візуалізація · небо над Карпатами в ніч на 14.12.2026'),
           (12.8, 15.9, 'Художня візуалізація комети'),
           (16.2, 21.2, 'Форма Фаетона — художня; розмір ≈ 5,8 км — NASA'),
           (21.6, 27.3, 'Орбіти в масштабі — NASA/JPL · планети на 14.12.2026'),
           (27.8, 29.9, 'Фаетон у перигелії: 0,14 а.о. від Сонця — художня візуалізація'),
           (30.3, 37.6, 'Потік пилу Гемінід — художня візуалізація'),
           (38.0, 47.8, 'Земля вночі: NASA Black Marble · метеори — художньо'),
           (48.3, 55.8, 'Натрієвий хвіст: SOHO (NASA/ESA), Zhang et al., 2023'),
           (56.3, 58.7, 'DESTINY+ (JAXA) — художня модель'),
           (59.2, 64.5, 'Місяць 13.12.2026: освітлений на 17 %, заходить ≈ 20:30'),
           (64.95, 81.0, 'Небо над Карпатами — розрахунок на 13–14.12.2026')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 31.0
END_CARD = 85.4
END_TITLE = 'Гемініди\nніч на 14 грудня'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'geminids', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
ORANGE = (255, 170, 95)
ICE = (175, 205, 255)
GREEN = (150, 235, 170)
SODIUM = (255, 200, 110)
RED = (255, 90, 80)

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

def _clampx(x, w=180):
    return min(1080 - w, max(w, x))

def _on(L, key, m=40):
    p = L.get(key)
    return p is not None and m < p[0] < 1080 - m and m < p[1] < 1920 - m

def DRAW(img, t, H_):
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 500)
    f_num = H_['font']('Unbounded.ttf', 46, 600)
    f_name = H_['font']('Unbounded.ttf', 84, 600)
    f_big = H_['font']('Unbounded.ttf', 120, 600)
    L = _lab(t)
    sh = L.get('shot')
    # B / L: the radiant in Gemini
    al = _fade(t, 9.3, 12.35) if sh == 'radiant' else _fade(t, 72.8, 75.5) if sh == 'show' else 0.0
    if al > 0 and _on(L, 'radiant', 120):
        x, y = L['radiant']
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((x - 26, y - 26, x + 26, y + 26), outline=ICE + (int(200 * al),), width=3)
        img.alpha_composite(lay)
        _text(img, (_clampx(x, 220), y + 66), 'радіант · сузір’я Близнят', f_sm, ICE, alpha=al)
    # C: «комета» — and then struck out («не комета»)
    al = _fade(t, 13.0, 15.85)
    if al > 0 and sh == 'comet' and L.get('nuc'):
        x, y = L['nuc']; tx, ty = min(x + 130, 950), y + 70
        _text(img, (tx, ty), 'комета', f_mid, (225, 240, 235), alpha=al)
        s = max(0.0, min(1.0, (t - 14.4) / 0.35))
        if s > 0:
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).line((tx - 80, ty + 2, tx - 80 + 160 * s, ty + 2), fill=RED + (int(255 * al),), width=6)
            img.alpha_composite(lay)
    # D: the name
    al = _fade(t, 19.75, 21.25)
    if al > 0:
        _text(img, (540, 215), 'ФАЕТОН', f_name, SUN_C, alpha=al)
        _text(img, (540, 300), 'астероїд (3200) · ≈ 5,8 км', f_sm, (215, 222, 236), alpha=al)
    # E: the orbits, the fall to the Sun, 750 °C
    if sh == 'orbit':
        al = _fade(t, 21.7, 27.3)
        ph = L.get('ph', [-999.0, -999.0])
        for key, name, col in (('sun', 'Сонце', SUN_C), ('mercury', 'Меркурій', (220, 215, 205)), ('venus', 'Венера', (255, 230, 180)), ('earth', 'Земля', ICE)):
            if al > 0 and _on(L, key, 60):
                x, y = L[key]
                # step aside for Phaethon's dot and its label when it passes by
                near = math.hypot(x - ph[0], y + 38 - ph[1] + 46)
                aw = max(0.0, min(1.0, (near - 90.0) / 60.0)) if key != 'sun' else 1.0
                _text(img, (_clampx(x, 110), y + (60 if key == 'sun' else 38)), name, f_sm, col, alpha=al * 0.9 * aw)
        if al > 0 and _on(L, 'ph', 60):
            x, y = L['ph']; _text(img, (_clampx(x - 20, 130), y - 46), 'Фаетон', f_sm, ORANGE, alpha=al)
        r_ = L.get('r')
        if r_ is not None:
            num = f'{r_:.2f}'.replace('.', ',')
            _text(img, (540, 272), f'до Сонця: {num} а.о.', f_num, (235, 238, 245), alpha=_fade(t, 22.0, 27.3))
            if r_ < 0.39: _text(img, (540, 340), 'ближче, ніж Меркурій', f_sm, ORANGE, alpha=_fade(t, 22.0, 27.3) * min(1.0, (0.39 - r_) / 0.05))
        al = _fade(t, 24.45, 27.35)
        if al > 0: _text(img, (540, 470), '750 °C', f_big, ORANGE, alpha=al)
    # G: the Earth in the stream
    al = _fade(t, 35.2, 37.6)
    if al > 0 and sh == 'river' and _on(L, 'earth_now', 60):
        x, y = L['earth_now']; _text(img, (_clampx(x, 170), y + 62), 'Земля · 14 грудня', f_sm, ICE, alpha=al)
    # H: the two labelled meteors
    for key, a, b, txt in (('feat1', 42.35, 44.45, '35 км/с'), ('feat2', 45.05, 47.7, '≈ 100 км над землею')):
        al = _fade(t, a, b, 0.25)
        if al > 0 and _on(L, key, 60):
            x, y = L[key]; _text(img, (_clampx(x + 40, 190), y + 56), txt, f_mid, GREEN, alpha=al)
    # I: Phaethon's sodium tail
    al = _fade(t, 50.2, 55.85)
    if al > 0 and sh == 'sodium' and _on(L, 'tail', 60):
        x, y = L['tail']; _text(img, (_clampx(x - 60, 190), y + 60), 'хвіст із натрію,\nне з пилу', f_sm, SODIUM, alpha=al)
    al = _fade(t, 48.3, 51.5)
    if al > 0 and sh == 'sodium' and _on(L, 'rock', 60):
        x, y = L['rock'][:2]; _text(img, (_clampx(x, 120), y - L['rock'][2] - 40), 'Фаетон', f_sm, ORANGE, alpha=al)
    # J: the probe
    al = _fade(t, 56.35, 58.65)
    if al > 0 and sh == 'probe':
        _text(img, (540, 250), 'DESTINY+', f_num, (255, 225, 170), alpha=al)
        _text(img, (540, 320), 'JAXA · старт 2028 · до Фаетона ~2030', f_sm, (215, 222, 236), alpha=al)
    # K: the Moon setting
    al = _fade(t, 62.25, 64.5)
    if al > 0 and sh == 'moon' and _on(L, 'moon', 60):
        x, y = L['moon']; _text(img, (_clampx(x, 200), y - 70), 'Місяць · заходить ≈ 20:30', f_sm, (235, 232, 220), alpha=al)
    # L: the clock running into the night
    al = _fade(t, 65.0, 75.55)
    if al > 0 and sh == 'show' and L.get('hour') is not None:
        h = L['hour']; day = 13 if h < 24 else 14; hh = int(h) % 24; mm = int((h - int(h)) * 60) // 5 * 5
        _text(img, (540, 300), f'{day} грудня · {hh:02d}:{mm:02d}', f_num, SUN_C, alpha=al)
    # M: twenty minutes in the dark
    al = _fade(t, 77.9, 81.05)
    if al > 0 and sh == 'eyes':
        m = L.get('mins', 0.0)
        _text(img, (540, 300), f'{int(m + 0.5)} хв у темряві', f_num, (225, 232, 245), alpha=al)
