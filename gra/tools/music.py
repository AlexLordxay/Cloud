# Музика гри «Політ зорі»: чотири теми (по одній на світ) і тема велетня. Мелодії власні, грають записані справжні інструменти (fluid.py) й орган.
#   python3 gra/tools/music.py t1 [шар…]   -> gra/site/snd/t1_bed.mp3 … ; теми t1 t2 t3 t4 boss. Дані для гри (акорди, такти) — у snd.json, ключ "th".
# Шари теми завжди в такт: bed — основа, move — рух, lead — мелодія, lead2 — другий голос, crown — фінал, danger — тривога.
# Смак автора (MUSIC.md): орган у дусі «Інтерстеллара», хвилі динаміки; без басового гудіння, барабанів і синтетичного оркестру; підйоми лише плавні.
import json, math, os, re, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.io import wavfile
import imageio_ffmpeg
from fluid import SR, play, hall, place, filt, rms, hz

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../site/snd'); FF = imageio_ffmpeg.get_ffmpeg_exe(); PRE = .25; TAIL = 7.
R = np.random.default_rng(5)
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
Q = {'': (0, 4, 7), 'm': (0, 3, 7), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'm9': (0, 3, 7, 10, 14), 'add9': (0, 4, 7, 14), 'madd9': (0, 3, 7, 14), 'sus2': (0, 2, 7), 'sus': (0, 5, 7), '7': (0, 4, 7, 10), '7sus': (0, 5, 7, 10), 'lyd': (0, 4, 7, 11, 18), 'dim': (0, 3, 6, 9), '7b9': (0, 4, 7, 10, 13), '6': (0, 4, 7, 9)}


def chord(s):
    """«Bb/F» -> (бас, [класи висот від основного тону])"""
    m = re.match(r'^([A-G][b#]?)([a-z0-9]*)(?:/([A-G][b#]?))?$', s); p = lambda x: (PC[x[0]] + (x[1:] == '#') - (x[1:] == 'b')) % 12; r = p(m[1]); return (p(m[3]) if m[3] else r), [(r + i) % 12 for i in Q[m[2]]]


def tones(pcs, lo, n):
    """n звуків акорду вгору від lo"""
    return [m for m in range(lo, lo + 60) if m % 12 in pcs][:n]


def voice(seq, lo, hi, n):
    """голосоведення: кожен наступний акорд — найближчий до попереднього"""
    import itertools; out = []; last = None
    for _, pcs in seq:
        c = [m for m in range(lo, hi + 1) if m % 12 in pcs]; best = None
        for v in itertools.combinations(c, n):
            if len({m % 12 for m in v}) < min(n, len(set(pcs[:4]))) or min(b - a for a, b in zip(v, v[1:])) < 2: continue
            k = sum(abs(a - b) for a, b in zip(v, last)) if last else abs(sum(v) / n - (lo + hi) / 2) * 2
            k += .15 * sum(max(0, b - a - 9) for a, b in zip(v, v[1:]))
            if best is None or k < best[0]: best = (k, v)
        last = best[1]; out.append(last)
    return out


class Th:
    """тема: довжина такту, акорди по тактах, мелодія"""
    def __init__(s, bar, steps, ch, mel, unit):
        s.bar, s.steps, s.st, s.nb, s.C = bar, steps, bar / steps, len(ch), [chord(c) for c in ch]; s.L = int(round(s.nb * bar * SR)); s.sec = s.nb * bar; s.mel = []; t = 0
        for m, d in mel:
            if m: s.mel.append((t * unit, d * unit, m))
            t += d
        assert abs(t * unit - s.sec) < 1e-6, (t * unit, s.sec)
    def at(s, t): return s.C[int(t / s.bar + 1e-6) % s.nb]


WAVE = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
IR = {}


class Mix:
    def __init__(s, th): s.th = th; s.parts = []
    def add(s, ins, notes, db, pan=0., width=1., near=.8, wet=.4, cc=(), jit=.006, air=0., lp=0, ped=False, pipes=None, echo=None):
        """партія: db — гучність у міксі; near — близько чи далеко; wet — скільки зали; ped — педаль рояля на кожен такт"""
        s.parts.append(dict(ins=ins, notes=[(t + R.normal(0, jit), d, m, float(np.clip(v * (1 + R.normal(0, .06)), .05, 1))) for t, d, m, v in notes], db=db, pan=pan, width=width, near=near, wet=wet, cc=list(cc), air=air, lp=lp, ped=ped, pipes=pipes, echo=echo))
    def one(s, p):
        th = s.th; n = th.L; cc = p['cc']; N = [(t % th.sec, d, m, v) for t, d, m, v in p['notes']]
        if p['ped']: cc = cc + [e for b in range(th.nb + 1) for e in ((max(0, b * th.bar - .03), 64, 0), (b * th.bar + .05, 64, 127))] + [(th.sec + 2.2, 64, 0)]
        if p['pipes']:
            x = np.zeros((n + int(TAIL * SR), 2))
            for t, d, m, v in N:
                for c, q in enumerate((-1, 1)): y = pipe(m, d, *p['pipes'][0], **p['pipes'][1]); i = int(t * SR); y = y[:len(x) - i]; x[i:i + len(y), c] += y * v; x[i:i + len(y), 1 - c] += y * v * .25
        else: x = play(p['ins'], N, th.sec + TAIL, cc)
        y = x[:n].copy(); k = len(x) - n; y[:k] += x[n:]; e = np.sqrt((y.mean(1)[:n // 4410 * 4410].reshape(-1, 4410) ** 2).mean(1)); y *= 10 ** (p['db'] / 20) / (np.percentile(e[e > e.max() * .08], 80) + 1e-9)      # рівень — за тими миттями, коли партія справді грає
        if p['lp']: y = filt(np.concatenate([y[-SR:], y]), p['lp'], 'lowpass')[SR:]
        if p['air']: y = y + p['air'] * filt(np.concatenate([y[-SR:], y]), 2500, 'highpass', 1)[SR:]
        y = place(y, p['pan'], p['width'], p['near'])
        if p['echo']:
            z = y
            for _ in range(4): z = np.roll(z[:, ::-1], int(p['echo'][0] * SR), 0) * p['echo'][1]; z = filt(np.concatenate([z[-SR:], z]), 3800, 'lowpass', 1)[SR:]; y = y + z
        return y, y * p['wet'] * (1.5 - .5 * p['near'])
    def out(s, sec=4.2, bright=1., seed=1):
        with ThreadPoolExecutor(4) as ex: o = list(ex.map(s.one, s.parts))
        dry, w = sum(a for a, _ in o), sum(b for _, b in o); ir = hall(sec, seed, bright, .028); n = s.th.L; h = np.zeros((n, 2)); m = min(n, len(ir)); h[:m] = ir[:m]; return dry + np.fft.irfft(np.fft.rfft(w, axis=0) * np.fft.rfft(h, axis=0), n, axis=0)


def pipe(m, dur, ranks, at=.03, rel=.25, chiff=.05, trem=0.):
    """труба органа: кілька регістрів, легке «чух» на початку, ледь помітне розладнання"""
    n = int((dur + rel) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for mul, amp, harm in ranks:
        f = hz(m) * mul
        for d in (-.0008, .001):
            fr = f * (1 + d + R.normal(0, .0005)); ph = 2 * np.pi * fr * t + trem * np.sin(2 * np.pi * 5.1 * t)
            for h, a in enumerate(harm, 1):
                if fr * h < 9500: y += amp * a * np.sin(ph * h + R.uniform(0, 6.28))
    e = np.clip(t / at, 0, 1); e = e * e * (3 - 2 * e) * np.clip((dur + rel - t) / rel, 0, 1) ** 1.6; c = filt(R.standard_normal(n), [min(hz(m) * 2, 5000), min(hz(m) * 5, 9000)], 'bandpass') * np.exp(-t / .03) * chiff; return y * e + c


FLUTE = [(1, 1, (1, .16, .05)), (2, .33, (1, .08))]
PRINC = [(1, 1, (1, .42, .26, .12, .06)), (2, .42, (1, .25, .1)), (3, .14, (1, .1))]
FULL = [(1, 1, (1, .5, .34, .2, .12, .07)), (2, .62, (1, .32, .16, .08)), (3, .30, (1, .2, .08)), (4, .24, (1, .14)), (6, .08, (1,))]
REED = [(1, 1, (1, .82, .66, .5, .4, .3, .22, .16, .11, .07)), (2, .35, (1, .6, .4, .25, .15))]
n = lambda s: {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[s[0]] + s.count('#') - s.count('b') + 12 * (int(s[-1]) + 1)
mel = lambda s: [(None if a[0] == '-' else n(a[0]), float(a[1])) for a in (x.split(':') for x in s.split())]

T = dict(
    # «Дорога додому»: хвиляста 6/8, рояль і арфа, орган здалеку; ре мінор, що в кінці світлішає
    t1=Th(2.4, 12, 'Dm9 Bbmaj7 F C/E Dm Am7 Bbmaj7 C Gm9 F/A Bbmaj7 C Dm Bbmaj7 F/C C Bbadd9 C Dsus2 D'.split(),
          mel('A4:3 D5:2 E5:1 F5:4 E5:1 D5:1 C5:3 A4:3 G4:4 A4:2 D5:3 F5:2 G5:1 A5:4 G5:1 E5:1 F5:3 D5:3 E5:6 Bb5:3 A5:2 G5:1 A5:4 F5:2 F5:2 G5:2 D5:2 E5:4 C5:2 F5:3 E5:2 D5:1 D5:2 F5:2 Bb5:2 A5:5 G5:1 G5:6 F5:3 D6:3 C6:3 G5:3 A5:6 F#5:4 -:2'), .4),
    # «До Сонця»: сім восьмих (2+2+3), маримба, цимбали, гітара; усе рухається й блищить
    t2=Th(2.1, 14, 'Em9 G D A Em9 G D/F# A Cmaj7 D Em Bm7 Cmaj7 G/B Am7 B7sus Em Cmaj7 G D Am7 Cmaj7 D Dsus2'.split(),
          mel('B4:2 E5:2 F#5:3 G5:4 F#5:3 A5:2 F#5:2 D5:3 E5:7 B4:2 E5:2 G5:3 B5:4 A5:3 A5:2 E5:2 F#5:3 E5:4 C#5:3 E5:2 G5:2 B5:3 A5:4 F#5:3 G5:2 F#5:2 E5:3 D5:4 B4:3 C5:2 E5:2 G5:3 G5:4 D5:3 E5:2 D5:2 C5:3 F#5:7 G5:2 B5:2 E6:3 E6:4 D6:3 B5:2 D6:2 G5:3 A5:7 C6:2 B5:2 A5:3 G5:4 E5:3 F#5:2 A5:2 D6:3 A5:5 -:2'), .3),
    # «За край»: повільний холодний вальс, скляні й дзвінкі звуки, багато порожнечі
    t3=Th(2.4, 6, 'Bmadd9 Bm7 Glyd G D/A D/A F#m7 F#m7 Em9 Em9 Gmaj7 Gmaj7 Aadd9 A F#m7 Bm7 Gmaj7 Glyd Em9 F#m7'.split(),
          mel('F#5:4 C#5:2 D5:6 F#5:4 E5:2 B4:6 A5:4 F#5:2 D5:4 E5:2 C#5:6 A4:4 B4:2 G5:4 F#5:2 E5:4 B4:2 D5:4 F#5:2 B5:6 C#6:4 B5:2 A5:6 F#5:4 B5:2 A5:4 C#5:2 D5:4 F#5:2 G5:6 F#5:4 E5:2 C#5:4 -:2'), .4),
    # «Серце Галактики»: органна токата шістнадцятками, рояль октавами, дзвони; до мінор, останній такт — мажор
    t4=Th(2.0, 16, 'Cm Cm Ab Ab Eb Eb Bb/D Bb/D Fm Fm Ab Bb Cm Cm Gm7 Gm7 Abmaj7 Abmaj7 Eb/G Eb/G Fm7 Bb Csus C'.split(),
          mel('Eb5:4 G5:4 G5:6 F5:2 Eb5:4 C5:4 Eb5:6 F5:2 G5:4 Bb5:4 Bb5:6 Ab5:2 F5:4 D5:4 Bb4:6 C5:2 Ab5:4 C6:4 C6:6 Bb5:2 Ab5:4 Eb5:4 F5:4 D5:4 Eb5:4 G5:4 C6:8 Bb5:4 G5:4 D5:6 F5:2 Eb5:4 Ab5:4 C6:6 Eb6:2 Bb5:4 Eb6:4 Eb6:6 D6:2 C6:4 Ab5:4 Bb5:4 F5:4 G5:4 F5:4 E5:6 -:2'), .25),
    # велетень: мі фригійський, уперта хода 3+3+2
    boss=Th(1.92, 16, 'Em Em F F Em Em Dm7 B7b9 Am Am F F C Dm7 B7sus B7b9'.split(),
            mel('E5:8 F5:4 E5:4 A5:8 C6:4 A5:4 G5:8 E5:4 G5:4 F5:8 D#5:8 E5:4 A5:4 C6:8 C6:4 A5:4 F5:8 G5:4 C6:4 D6:8 E6:8 D#6:8'), .24))


def swell(th, a, b, per=1):
    """орган дихає: гучність росте й спадає за per тактів"""
    return [(t, 11, a + (b - a) * WAVE((t / (per * th.bar)) % 1)) for t in np.arange(0, th.sec + 2, .12)]


def pads(th, lo, hi, k, per, v=.6, over=.35):
    """довгі акорди: сусідні однакові ноти зв'язано"""
    V = voice(th.C, lo, hi, k); o = []
    for j in range(k):
        b = 0
        while b < th.nb:
            e = b + 1
            while e < th.nb and V[e][j] == V[b][j] and e - b < per: e += 1
            o.append((b * th.bar - .1, (e - b) * th.bar + over, V[b][j], v)); b = e
    return o


phr = lambda th, t, bars=4: .72 + .28 * math.sin(math.pi * ((t / th.bar) % bars) / bars)      # дихання фрази


def arp(th, pat, lo, k, dur, v0=.5, acc=None, skip=(), every=1, off=0):
    """фігура: pat — які звуки акорду на кожну дрібну долю (список таких візерунків по черзі на такти)"""
    o = []
    for b in range(th.nb):
        P = pat[b % len(pat)]; tn = tones(th.C[b][1], lo, k)
        for i, q in enumerate(P):
            if q is None: continue
            t = b * th.bar + (i * every + off) * th.st; a = (acc or {}).get(i, .72); o.append((t, dur, tn[q], v0 * a * phr(th, t)))
    return o


def bass(th, lo, v=.5, d=.9):
    f = lambda pc: min(m for m in range(lo, lo + 12) if m % 12 == pc); return [(b * th.bar, th.bar * d, f(c[0]), v * phr(th, b * th.bar)) for b, c in enumerate(th.C)]


def sing(th, v=.62, oct=0, leg=.98, shift=0.): return [(t + shift, d * leg, m + 12 * oct, v * (.86 + .14 * min(1, d / 1.2)) * (.9 + .012 * (m - 72))) for t, d, m in th.mel]


def gliss(th, t, d, lo, k, v, up=True):
    tn = tones(th.at(t)[1], lo, k); tn = tn if up else tn[::-1]; return [(t + d * (i / k) ** 1.15, .9, m, v * (.55 + .45 * i / k)) for i, m in enumerate(tn)]


# ---------------------------------------------------------------- тема 1
def t1_bed(th):
    s = Mix(th); lh = []
    for b, (r, p) in enumerate(th.C):
        lo = min(m for m in range(38, 50) if m % 12 == r); u = tones(p, lo + 5, 5); t = b * th.bar
        for i, m, v in ((0, lo, .62), (2, u[0], .40), (3, u[1], .46), (5, u[2], .38)) if b % 2 == 0 else ((0, lo, .58), (1, u[0], .34), (2, u[1], .38), (3, u[2], .46), (4, u[1], .34), (5, u[3], .36)): lh.append((t + i * .4, 1.6, m, v * phr(th, t + i * .4)))
    s.add('soft', lh, -19, -.12, 1.3, .9, .34, ped=True); s.add('organ2', pads(th, 57, 77, 3, 3), -27, .15, 2.2, .35, 1.0, swell(th, 50, 104, 2), air=.3)
    s.add('', pads(th, 69, 88, 2, 4, .5, .9), -33, 0, 1, .4, 1.3, pipes=((FLUTE,), dict(at=1.3, rel=1.5, chiff=0, trem=.12))); s.add('harm', [(b * th.bar + 1.2, 2.2, tones(th.C[b][1], 76, 3)[b % 3], .4) for b in range(1, th.nb, 2)], -33, .6, 1, .4, 1.1); return s.out(4.4, .9, 1)


def t1_move(th):
    s = Mix(th); A = {0: 1., 3: .82, 6: .95, 9: .82}
    s.add('harp', arp(th, [[0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1], [0, 2, 1, 3, 2, 4, 3, 5, 4, 6, 5, 7], [0, 1, 2, 3, 4, 5, 6, 7, 6, 4, 5, 3], [7, 6, 5, 4, 5, 3, 4, 2, 3, 1, 2, 0]], 50, 8, 1.2, .56, A), -20, .35, 1.5, .85, .42, air=.5, echo=(.6, .26))
    s.add('celesta', arp(th, [[None, None, None, 4, None, None, None, None, None, 5, None, 3], [None, None, 5, None, None, None, 4, None, None, None, None, 6]], 64, 8, .8, .42), -28, -.65, 1.5, .5, .9, echo=(.4, .4)); return s.out(3.4, 1.1, 2)


def t1_lead(th):
    s = Mix(th); s.add('piano', sing(th, .66) + sing(th, .40, 1), -18, .05, 1.2, .95, .40, ped=True, air=.4); s.add('', sing(th, .6, 0, 1.0), -26, -.3, 1, .45, 1.2, pipes=((FLUTE,), dict(at=.16, rel=.6, chiff=.05, trem=.18)))
    s.add('vibra', sing(th, .4, 1, .9, .02), -31, .55, 1.6, .5, 1.0); return s.out(4.6, 1., 3)


def t1_lead2(th):
    """другий голос: гітара відповідає мелодії в паузах"""
    s = Mix(th); o = []; P = [(2, 2), (4, 1), (6, 3), (8, 2), (9, 4), (10, 3)]
    for b in range(th.nb):
        tn = tones(th.C[b][1], 62, 8)
        for i, q in (P if b % 4 != 3 else [(0, 5), (2, 4), (4, 3), (6, 2), (8, 3), (10, 1)]): o.append((b * th.bar + i * th.st, 1.1, tn[q + (b % 2)], .55 * phr(th, b * th.bar + i * .2)))
    s.add('guitar', o, -19, -.3, 1, .9, .45, air=.4, echo=(.6, .22)); s.add('glock', [(t, .8, m + 12, v * .6) for t, d, m, v in o[::5]], -32, .7, 1, .4, 1.1); s.add('vibra', pads(th, 65, 82, 2, 1, .42, 0), -28, .4, 1.8, .6, .9); return s.out(4., 1.1, 4)


def crown(th, lo=55, hi=79, tin='tube', big='piano', seed=5):
    """фінал: повний орган, рояль октавами, дзвони, арфові злети; мелодія вгорі на весь голос"""
    s = Mix(th); s.add('', pads(th, lo, hi, 4, 2, .6, .25), -21, 0, 1, .5, .9, pipes=((FULL,), dict(at=.5, rel=1.1, chiff=0, trem=.07))); s.add('organ2', pads(th, lo + 5, hi + 5, 4, 2, .8, .2), -22, 0, 2.4, .6, .8, swell(th, 84, 120, 2), air=.4)
    pn = []
    for b, (r, p) in enumerate(th.C):
        m = min(x for x in range(36, 48) if x % 12 == r); t = b * th.bar; u = tones(p, m + 10, 6); pn += [(t, 1.8, m, .80), (t, 1.8, m + 12, .72)]
        for i in range(2, th.steps, 2 if th.steps < 13 else 4): pn.append((t + i * th.st, .9, u[(i // 2) % 5], .58 * phr(th, t)))
    s.add(big, pn, -20, -.1, 1.5, .95, .35, ped=True, air=.3); s.add('piano', sing(th, .82, 1) + sing(th, .7), -19, .1, 1.3, .95, .45, air=.5)
    s.add('', sing(th, .7, 1, 1.02), -25, .1, 1, .6, 1.0, pipes=((PRINC,), dict(at=.10, rel=.6, chiff=.04, trem=.15))); s.add(tin, [(b * th.bar, 3.2, tones(th.C[b][1], 62, 4)[b // 2 % 3], .6) for b in range(0, th.nb, 2)], -26, -.5, 1.4, .5, 1.1)
    s.add('harp', [x for b in range(1, th.nb, 2) for x in gliss(th, (b + 1) * th.bar - th.bar * .75, th.bar * .72, 55, 14, .62)], -23, .5, 1.6, .8, .6, air=.6); s.add('glock', sing(th, .5, 1, .8)[::2], -30, .6, 1, .5, 1.1); return s.out(4.8, 1.2, seed)


def danger(th, ins='muted', glass=True, seed=6):
    """тривога: повторювані низькі ноти рояля впівголоса, сухі відповіді, дрож скла за півтона від акорду"""
    s = Mix(th); o = []; w = []; G = {12: (0, 3, 5, 6, 9, 11), 14: (0, 2, 4, 7, 8, 10, 11), 6: (0, 1, 2, 3, 4, 5), 16: (0, 3, 6, 8, 11, 14)}[th.steps]
    for b, (r, p) in enumerate(th.C):
        m = min(x for x in range(40, 52) if x % 12 == r); five = m + 7; up = .62 + .38 * (b % 4) / 3
        for i in range(th.steps if th.steps > 6 else 12):
            st = th.st if th.steps > 6 else th.st / 2; a = 1. if i in G else .5; o.append((b * th.bar + i * st, .14, (m, m, five, m, m + 12, m)[i % 6], .62 * a * up))
            if i in G and i % 2: w.append((b * th.bar + i * st, .2, tones(p, 72, 4)[i % 3] + (1 if i % 5 == 0 else 0), .5 * up))
    s.add('soft', o, -19, -.15, 1.6, .9, .30); s.add(ins, w, -25, .6, 1.4, .8, .6, echo=(th.st * 3, .3))
    for q, d in ((-.7, 0), (.7, 1)): s.add('glass', [(b * th.bar, 2 * th.bar + .3, tones(th.C[b][1], 76, 3)[d] + d, .5) for b in range(0, th.nb, 2)], -30, q, 1, .5, 1.0, [(t, 11, 55 + 50 * WAVE(t / (2 * th.bar)) * (.7 + .3 * math.sin(2 * math.pi * 6 * t))) for t in np.arange(0, th.sec + 1, .04)])
    s.add('', pads(th, 52, 69, 3, 2, .6, .2), -25, 0, 1, .5, .8, pipes=((REED,), dict(at=.9, rel=.8, chiff=0, trem=.12)), lp=1900); return s.out(3.6, .9, seed)


# ---------------------------------------------------------------- тема 2
def t2_bed(th):
    s = Mix(th); g = []
    for b, (r, p) in enumerate(th.C):
        lo = min(m for m in range(40, 52) if m % 12 == r); u = tones(p, lo + 6, 6)
        for i, m, v in ((0, lo, .68), (2, u[1], .42), (4, u[2], .5), (6, u[1], .36), (8, u[3], .56), (10, u[2], .40), (12, u[1], .42)): g.append((b * th.bar + i * th.st, .9, m, v * phr(th, b * th.bar)))
    s.add('guitar', g, -19, -.25, 1, .92, .30, air=.5); s.add('steel', [(t + .004, d, m + 12, v * .6) for t, d, m, v in g if m < 62], -27, .45, 1, .8, .5, air=.5); s.add('organ2', pads(th, 59, 79, 3, 2), -27, .1, 2.2, .4, 1., swell(th, 44, 110, 2), air=.4); return s.out(3.2, 1.1, 21)


def t2_move(th):
    s = Mix(th); A = {0: 1., 4: .9, 8: 1., 11: .8}
    s.add('marimba', arp(th, [[0, 2, 1, 2, 3, 2, 1, 2, 4, 2, 3, 2, 1, 2], [0, 2, 1, 2, 3, 2, 1, 2, 5, 4, 3, 4, 2, 3]], 57, 8, .2, .62, A), -19, .3, 1.5, .9, .32, air=.6); s.add('dulcimer', arp(th, [[3, None, None, None, 4, None, None, None, 5, None, None, 6, None, None], [4, None, None, None, 3, None, None, 5, 6, None, None, 4, None, 7]], 64, 9, .8, .55), -23, -.55, 1.5, .8, .5, air=.5, echo=(.45, .34)); return s.out(2.6, 1.2, 22)


def t2_lead(th):
    s = Mix(th); s.add('vibra', sing(th, .72), -19, .1, 1.5, .9, .5, air=.3); s.add('dulcimer', sing(th, .62) + [(t + .15, .3, m, .36) for t, d, m in th.mel if d > .8] + [(t + .30, .3, m, .30) for t, d, m in th.mel if d > .8], -23, -.25, 1.2, .9, .4, air=.5); s.add('', sing(th, .5, 1, 1.), -30, .4, 1, .5, 1.1, pipes=((FLUTE,), dict(at=.08, rel=.5, chiff=.07, trem=.16))); return s.out(3.6, 1.1, 23)


def t2_lead2(th):
    s = Mix(th); o = []
    for b in range(th.nb):
        tn = tones(th.C[b][1], 66, 9); P = [(8, 3), (10, 4), (11, 5), (12, 6)] if b % 2 == 0 else [(0, 7), (2, 6), (4, 4), (7, 5), (9, 3)]
        for i, q in P: o.append((b * th.bar + i * th.st, .7, tn[q], .6 * phr(th, b * th.bar)))
    s.add('kalimba', o, -19, -.35, 1, .95, .4, air=.4, echo=(.45, .3)); s.add('harp', [x for b in range(3, th.nb, 4) for x in gliss(th, b * th.bar + 1.05, .95, 60, 12, .5)], -25, .5, 1.6, .7, .7); s.add('celesta', [(t + .6, .6, m + 12, v * .5) for t, d, m, v in o[::3]], -30, .7, 1.4, .5, 1.); return s.out(3., 1.2, 24)


# ---------------------------------------------------------------- тема 3
def t3_bed(th):
    s = Mix(th); lo = [(b * th.bar, 4.4, min(m for m in range(35, 47) if m % 12 == c[0]), .5) for b, c in enumerate(th.C) if b % 2 == 0] + [(b * th.bar + .8 * (1 + b % 2), 3.2, tones(c[1], 54, 4)[1 + b % 2], .36) for b, c in enumerate(th.C)]
    s.add('soft', lo, -21, -.1, 1.5, .7, .8, ped=True)
    for q, j in ((-.8, 0), (.8, 1)): s.add('glass', [(b * th.bar - .2, 2 * th.bar + .5, voice(th.C, 62, 80, 2)[b][j], .5) for b in range(0, th.nb, 2)], -25, q, 1, .55, 1.0, [(t, 11, 40 + 75 * WAVE((t / (2 * th.bar) + .15 * j) % 1)) for t in np.arange(0, th.sec + 2, .1)])
    s.add('', pads(th, 57, 76, 3, 4, .5, 1.2), -28, 0, 1, .3, 1.5, pipes=((PRINC,), dict(at=1.8, rel=1.9, chiff=0, trem=.1)), lp=2600); return s.out(6.4, .8, 31)


def t3_move(th):
    s = Mix(th); s.add('box', arp(th, [[0, 2, 4, 3, 5, 4], [1, 3, 5, 4, 2, 3], [0, 3, 4, 6, 5, 3], [2, 4, 3, 5, 6, None]], 66, 8, 1., .6, {0: 1.}), -21, .4, 1.6, .8, .6, air=.3, echo=(.8, .42)); s.add('kalimba', arp(th, [[None, 3, None, None, 2, None], [None, None, 4, None, None, 5]], 62, 8, .6, .45), -27, -.6, 1, .7, .7, echo=(.6, .4)); return s.out(5., 1.1, 32)


def t3_lead(th):
    s = Mix(th); s.add('piano', sing(th, .56, 1) + sing(th, .44), -19, 0, 1.5, .8, .75, ped=True, air=.3); s.add('glass', sing(th, .5, 0, 1.05), -27, -.4, 1, .5, 1.1); s.add('tube', [(t, 3, m, .36) for t, d, m in th.mel if d > 2.3], -31, .65, 1, .25, 1.6); return s.out(6., 1., 33)


def t3_lead2(th):
    s = Mix(th); o = []
    for b in range(th.nb):
        tn = tones(th.C[b][1], 74, 8); o += [(b * th.bar + i * .4, 1.2, tn[q], .5) for i, q in ([(1, 4), (2, 3), (4, 2)] if b % 2 == 0 else [(0, 1), (3, 5)])]
    s.add('celesta', o, -20, -.35, 1.6, .75, .7, echo=(.8, .4), air=.3); s.add('harm', [(b * th.bar, 2.3, tones(th.C[b][1], 67, 3)[b % 3], .5) for b in range(0, th.nb, 2)], -26, .5, 1, .6, .9); return s.out(5.6, 1.2, 34)


# ---------------------------------------------------------------- тема 4
def t4_bed(th):
    s = Mix(th); o = []
    for b, (r, p) in enumerate(th.C):
        lo = min(m for m in range(36, 48) if m % 12 == r); u = tones(p, lo + 9, 5); t = b * th.bar; o += [(t, 1.7, lo, .62), (t, 1.7, lo + 12, .55)] + [(t + i * .125, .8, u[q], .42 * phr(th, t)) for i, q in ((3, 1), (6, 2), (8, 0), (11, 2), (14, 3))]
    s.add('soft', o, -19, -.15, 1.5, .9, .36, ped=True); s.add('organ2', pads(th, 58, 79, 4, 2), -25, 0, 2.4, .45, .9, swell(th, 46, 114, 4), air=.4); return s.out(4.8, 1., 41)


def t4_move(th):
    s = Mix(th); P = [[0, 2, 1, 3, 2, 4, 3, 5, 4, 2, 3, 1, 2, 0, 1, 2], [0, 2, 4, 1, 3, 5, 2, 4, 6, 3, 5, 7, 6, 5, 4, 3]]; A = {0: 1., 3: .85, 6: .9, 8: .95, 11: .85, 14: .9}; a = arp(th, P, 60, 8, .12, .62, A)
    for q, k in ((-.6, 0), (.6, 1)): s.add('', a[k::2], -24, q, 1, .75, .55, pipes=((PRINC,), dict(at=.006, rel=.16, chiff=.12)), jit=.003)
    s.add('organ', arp(th, P, 60, 8, .13, .7, A), -24, 0, 2., .8, .5, jit=.003, air=.3); s.add('harp', [(t, .7, m, v) for t, d, m, v in arp(th, P, 60, 8, .5, .5, A) if int(round(t / .125)) % 16 in (0, 3, 6, 8, 11, 14)], -23, .3, 1.6, .9, .4, air=.5, echo=(.375, .3)); return s.out(3.6, 1.1, 42)


def t4_lead(th):
    s = Mix(th); s.add('', sing(th, .7, 0, 1.02), -20, 0, 1, .7, .8, pipes=((PRINC,), dict(at=.07, rel=.5, chiff=.06, trem=.16))); s.add('piano', sing(th, .7, 1) + sing(th, .6), -20, .15, 1.4, .95, .45, ped=True, air=.4); s.add('celesta', sing(th, .5, 1, .8, .01), -29, -.6, 1.5, .6, 1.); return s.out(5., 1.1, 43)


def t4_lead2(th):
    s = Mix(th); o = []
    for b in range(th.nb):
        tn = tones(th.C[b][1], 70, 9); o += [(b * th.bar + i * .125, .5, tn[q], .56 * phr(th, b * th.bar)) for i, q in ([(4, 2), (6, 3), (8, 4), (12, 5), (14, 6)] if b % 2 == 0 else [(0, 7), (4, 5), (6, 4), (10, 6), (12, 3)])]
    s.add('vibra', o, -20, .35, 1.8, .9, .5, air=.3, echo=(.375, .36)); s.add('tube', [(b * th.bar, 3.5, tones(th.C[b][1], 60, 3)[b // 4 % 3], .5) for b in range(0, th.nb, 4)], -25, -.5, 1.4, .45, 1.1); return s.out(4.6, 1.1, 44)


# ---------------------------------------------------------------- велетень
def boss_a(th):
    """хода: рояль унизу октавами 3+3+2, глухий орган, далекий дзвін"""
    s = Mix(th); o = []; w = []; G = (0, 3, 6, 8, 11, 14)
    for b, (r, p) in enumerate(th.C):
        m = min(x for x in range(38, 50) if x % 12 == r); u = tones(p, 60, 5)
        for i in range(16):
            a = 1. if i in G else .46; o.append((b * th.bar + i * .12, .13, m + (12 if i in (3, 11) else 7 if i in (6, 14) else 0), .74 * a))
            if i in G: o.append((b * th.bar + i * .12, .2, m - (12 if m > 46 else 0) + 12, .6 * a)); w.append((b * th.bar + i * .12, .16, u[(i // 3) % 4], .66))
    s.add('piano', o, -17, -.1, 1.7, 1., .26, air=.3); s.add('marimba', w, -23, .45, 1.6, .85, .5, air=.4); s.add('', pads(th, 52, 70, 3, 2, .6, .1), -22, 0, 1, .6, .8, pipes=((REED,), dict(at=.25, rel=.5, chiff=.02, trem=.1)), lp=2600)
    s.add('church', [(b * th.bar, 4, tones(th.C[b][1], 50, 2)[0], .7) for b in range(0, th.nb, 4)], -23, -.5, 1.5, .35, 1.3); return s.out(3.8, 1., 51)


def boss_b(th):
    """лють: токата вгорі, мелодія язичковими трубами, дрібний дрож цимбал — вступає, коли велетень поранений"""
    s = Mix(th); P = [[0, 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 5, 6, 5, 4, 3], [7, 6, 5, 4, 6, 5, 4, 3, 5, 4, 3, 2, 4, 3, 2, 1]]; A = {0: 1., 3: .9, 6: .9, 8: 1., 11: .9, 14: .9}; a = arp(th, P, 64, 8, .11, .66, A)
    for q, k in ((-.7, 0), (.7, 1)): s.add('', a[k::2], -23, q, 1, .8, .5, pipes=((PRINC,), dict(at=.005, rel=.14, chiff=.14)), jit=.003)
    s.add('', sing(th, .7, 0, 1.02), -20, 0, 1, .75, .8, pipes=((REED,), dict(at=.05, rel=.4, chiff=.05, trem=.18)), lp=5200); s.add('piano', sing(th, .85, 1), -20, .1, 1.3, .95, .45, air=.4); s.add('dulcimer', [(b * th.bar + i * .12, .2, tones(th.C[b][1], 76, 3)[i % 2], .40 + .3 * i / 16) for b in range(3, th.nb, 4) for i in range(16)], -25, .6, 1.5, .8, .6)
    s.add('organ', pads(th, 64, 84, 3, 2, .8, .1), -25, 0, 2, .6, .8, swell(th, 70, 120, 2)); return s.out(3.8, 1.1, 52)


LAY = dict(t1=dict(bed=t1_bed, move=t1_move, lead=t1_lead, lead2=t1_lead2, crown=crown, danger=danger), t2=dict(bed=t2_bed, move=t2_move, lead=t2_lead, lead2=t2_lead2, crown=lambda th: crown(th, 57, 81, 'glock', 'guitar', 25), danger=lambda th: danger(th, 'marimba', seed=26)),
           t3=dict(bed=t3_bed, move=t3_move, lead=t3_lead, lead2=t3_lead2, crown=lambda th: crown(th, 54, 79, 'church', 'piano', 35), danger=lambda th: danger(th, 'box', seed=36)), t4=dict(bed=t4_bed, move=t4_move, lead=t4_lead, lead2=t4_lead2, crown=lambda th: crown(th, 55, 80, 'church', 'piano', 45), danger=lambda th: danger(th, 'marimba', seed=46)), boss=dict(a=boss_a, b=boss_b))
TARGET = dict(bed=-20, move=-21, lead=-18.5, lead2=-20, crown=-15, danger=-18, a=-16, b=-16.5)      # гучність шару на слух, LUFS


def lufs(x):
    """гучність за ITU BS.1770: зважування K, вікна .4 с, поріг"""
    y = filt(x, 60, 'highpass'); y = y + .58 * filt(y, 1700, 'highpass'); k = int(.4 * SR); e = (y ** 2).sum(1); e = np.array([e[i:i + k].mean() for i in range(0, len(e) - k, k // 4)]); l = -.691 + 10 * np.log10(e + 1e-12); g = l > -70; g2 = l > -.691 + 10 * math.log10(e[g].mean()) - 10; return -.691 + 10 * math.log10(e[g & g2].mean())


def save(name, x, tgt):
    x = filt(np.concatenate([x[-SR:], x]), 45, 'highpass')[SR:]; x = x * 10 ** ((tgt - lufs(x)) / 20); pk = np.abs(x).max(); x = np.where(np.abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((np.abs(x) - .7) / .28)), x); k = int(PRE * SR); w = f'/tmp/gra_{name}.wav'
    wavfile.write(w, SR, (np.clip(np.concatenate([x[-k:], x, x[:k]]), -1, 1) * 32767).astype(np.int16)); subprocess.run([FF, '-y', '-loglevel', 'error', '-i', w, '-codec:a', 'libmp3lame', '-b:a', '96k', os.path.join(OUT, name + '.mp3')], check=True); S, M = x[:, 0] - x[:, 1], x.sum(1); print(f'{name:10} пік {pk:.2f}  ширина {rms(S) / rms(M):.2f}  гребінь {20 * math.log10(np.abs(x).max() / rms(x)):.0f} дБ')


def pc4(c):
    """чотири ноти для звуків гри: акорд і, якщо тонів лише три, — додатковий, що не ріже слух"""
    r, p = c; p = list(dict.fromkeys(p))[:4]; root = p[0]
    if len(p) < 4: p.append((root + (2 if (root + 4) % 12 in p or (root + 2) % 12 not in p and (root + 5) % 12 in p else 10 if (root + 3) % 12 in p else 9)) % 12)
    return sorted(set(p))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); a = sys.argv[1:]
    for k in ([a[0]] if a and a[0] != 'meta' else []):
        for i, (l, f) in enumerate(LAY[k].items()):
            if len(a) > 1 and l not in a[1:]: continue
            R = np.random.default_rng(100 + 10 * list(LAY).index(k) + i); save(f'{k}_{l}' if k != 'boss' else 'boss_' + l, f(T[k]), TARGET[l])
    p = os.path.join(OUT, 'snd.json'); J = json.load(open(p))
    if not a or a[0] == 'meta': J['th'] = {k: dict(bar=t.bar, n=t.nb, grid=round(t.bar / t.steps / (2 if t.steps < 13 else 2), 4) if t.steps > 6 else t.bar / 24, ch=[pc4(c) for c in t.C]) for k, t in T.items()}; J['pre'] = PRE; json.dump(J, open(p, 'w')); print(J['th']['t1'])
