# «Політ зорі»: дані карти неба. З каталогу зір і ліній сузір'їв (videos/tools/data/sky, d3-celestial, BSD) робить site/skydata.js,
# з панорами Чумацького Шляху (ESO/S. Brunier, CC BY 4.0) — site/tex/milky.webp: лише сяйво й темні хмари, без зір (зорі малює гра за каталогом).
#   python3 gra/tools/sky.py            — дані й тло;  python3 gra/tools/sky.py data — лише дані
import base64, json, math, os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', 'site'); DATA = os.path.join(HERE, '..', '..', 'videos', 'tools', 'data', 'sky')
D = math.pi / 180
vec = lambda ra, dec: np.array([math.cos(dec * D) * math.cos(ra * D), math.cos(dec * D) * math.sin(ra * D), math.sin(dec * D)])
# порядок на карті: від малих до великих; разом рівно 120 зір — стільки, скільки сховано на 40 рівнях
ORDER = ['Cas', 'Del', 'Lyr', 'CrB', 'UMi', 'Cyg', 'Aql', 'Aur', 'Leo', 'Tau', 'UMa', 'Ori']

def data():
    J = lambda f: json.load(open(os.path.join(DATA, f)))['features']
    S = sorted([(f['properties']['mag'], *f['geometry']['coordinates'], float(f['properties'].get('bv') or .6)) for f in J('stars.6.json')])
    V = np.array([vec(s[1], s[2]) for s in S]); L = {f['id']: f['geometry']['coordinates'] for f in J('constellations.lines.json')}
    near = lambda p: int(np.argmax(V @ vec(*p)))
    out, total = [], 0
    for c in ORDER:
        edges = [];
        for seg in L[c]:
            ids = [near(p) for p in seg]
            for a, b in zip(ids, ids[1:]):
                if a != b and (a, b) not in edges and (b, a) not in edges: edges.append((a, b))
        nb = {}
        for a, b in edges: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
        # черга зір: обходимо фігуру вглиб від кінцевої зорі, щоб кожна нова продовжувала лінію
        order, seen = [], set()
        while len(seen) < len(nb):
            rest = [n for n in nb if n not in seen]; st = [min(rest, key=lambda n: (len(nb[n]) > 1, n))]
            while st:
                n = st.pop()
                if n in seen: continue
                seen.add(n); order.append(n); st += sorted([m for m in nb[n] if m not in seen], key=lambda m: V[m] @ V[n])
        P = V[order]; ctr = P.mean(0); ctr /= np.linalg.norm(ctr)
        for _ in range(60):      # центр найменшого кола довкола фігури
            far = P[np.argmin(P @ ctr)]; ctr = ctr + .06 * (far - ctr); ctr /= np.linalg.norm(ctr)
        r = math.degrees(math.acos(min(1, float((P @ ctr).min())))); ra, dec = math.degrees(math.atan2(ctr[1], ctr[0])) % 360, math.degrees(math.asin(ctr[2]))
        pos = {n: i for i, n in enumerate(order)}; total += len(order)
        out.append(dict(id=c.lower(), ra=round(ra, 3), dec=round(dec, 3), r=round(r, 2), s=order, e=[[pos[a], pos[b]] for a, b in edges])); print(c, len(order), 'зір, ліній', len(edges), f'центр {ra:.1f} {dec:.1f} радіус {r:.1f}')
    b = b''.join(struct.pack('<HhBB', int(round((s[1] % 360) / 360 * 65535)), int(round(s[2] / 90 * 32767)), int(round((s[0] + 1.6) * 30)), int(round(max(0, min(1, (s[3] + .4) / 2.4)) * 255))) for s in S)
    lic = open(os.path.join(DATA, 'LICENSE-d3-celestial')).read().strip()
    with open(os.path.join(SITE, 'skydata.js'), 'w', encoding='utf8') as f:
        f.write('// Зроблено gra/tools/sky.py, руками не правити. Зорі до 6-ї величини (Hipparcos/Yale) і лінії сузір\'їв — d3-celestial:\n/*\n' + lic.replace('*/', '* /') + '\n*/\n"use strict";\n')
        f.write('// 6 байтів на зорю: пряме піднесення (0…65535 = 0…360°), схилення (±32767 = ±90°), величина (·30, від −1,6), колір B−V\nconst SKY6 = "' + base64.b64encode(b).decode() + '";\n')
        f.write('// ra, dec, r — центр і радіус фігури в градусах; s — номери зір у каталозі в порядку запалювання; e — лінії між ними\nconst CONG = ' + json.dumps(out, separators=(',', ':')) + ';\n')
    print('разом зір у фігурах', total, '| каталог', len(S), '| skydata.js', os.path.getsize(os.path.join(SITE, 'skydata.js')) // 1024, 'КБ')

def milky(W=2048, H=1024):
    from scipy import ndimage as nd
    im = Image.open(os.path.join(DATA, 'eso0932a.jpg')).convert('RGB').resize((3000, 1500), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
    # зорі геть: розмикання (мінімум, тоді максимум), далі м'яке згладжування; дрібні темні хмари лишаються
    yy, xx = np.mgrid[-4:5, -4:5]; disk = xx * xx + yy * yy <= 18
    o = np.stack([nd.gaussian_filter(nd.grey_opening(nd.gaussian_filter(a[..., i], .8, mode='wrap'), footprint=disk, mode='wrap'), 3.4, mode='wrap') for i in range(3)], -1)
    ra = (np.arange(W) + .5) / W * 360; dec = 90 - (np.arange(H) + .5) / H * 180; R, E = np.meshgrid(ra * D, dec * D); v = np.stack([np.cos(E) * np.cos(R), np.cos(E) * np.sin(R), np.sin(E)], -1)
    ngp, gc = vec(192.85948, 27.12825), vec(266.40510, -28.93617); gc = gc - ngp * (gc @ ngp); gc /= np.linalg.norm(gc); gy = np.cross(ngp, gc)
    l = np.arctan2(v @ gy, v @ gc); b = np.arcsin(np.clip(v @ ngp, -1, 1)); x = ((.5 - l / (2 * math.pi)) % 1) * 3000 - .5; y = (.5 - b / math.pi) * 1500 - .5
    q = np.stack([nd.map_coordinates(o[..., i], [y, x], order=1, mode='grid-wrap') for i in range(3)], -1)
    g = np.percentile(q, 12); q = np.clip((q - g) / (np.percentile(q, 99.7) - g), 0, 1) ** 1.12; q *= np.array([1, .97, 1.04])
    Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).save(os.path.join(SITE, 'tex', 'milky.webp'), quality=90, method=6); print('milky.webp', os.path.getsize(os.path.join(SITE, 'tex', 'milky.webp')) // 1024, 'КБ')

data()
if sys.argv[1:] != ['data']: milky()
