# Записи справжніх інструментів (SoundFont MuseScore General, ліцензія MIT, частково CC0) через fluidsynth: ноти -> стерео, плюс «зала» й розміщення в просторі.
#   Потрібно: apt-get install fluidsynth musescore-general-soundfont; pip install numpy scipy imageio_ffmpeg
import math, os, struct, subprocess, tempfile, warnings
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100; warnings.filterwarnings('ignore', category=wavfile.WavFileWarning)
SF = os.environ.get('SF', '/usr/share/sounds/sf3/MuseScore_General_Full.sf3')
FL = os.environ.get('FL', '/usr/share/sounds/sf2/FluidR3_GM.sf2')      # apt: fluid-soundfont-gm (MIT) — ті самі інструменти, але записані в стерео
STEREO = {'harp', 'organ', 'organ2', 'vibra', 'guitar', 'celesta', 'kalimba', 'marimba', 'dulcimer', 'tube', 'glass', 'steel', 'church', 'bdrum', 'rcym', 'taiko', 'glock'}
OCT = dict(tube=-24, harm=-24, church=-12)      # ці записи звучать вище за написане (виміряно за спектром); дзвіночки (glock) нижче від 86 фальшивлять — переносимо їх октавою вище
rng = np.random.default_rng(11)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
# назва -> (банк, програма)
INS = dict(piano=(0, 0), soft=(8, 0), celesta=(0, 8), glock=(0, 9), box=(0, 10), vibra=(0, 11), marimba=(0, 12), tube=(0, 14), dulcimer=(0, 15), organ=(0, 19), organ2=(8, 19), reed=(0, 20), guitar=(0, 24), harm=(0, 31),
           harp=(0, 46), church=(8, 14), bottle=(0, 76), glass=(0, 92), kalimba=(0, 108), koto=(0, 107), santur=(0, 15), steel=(0, 25), muted=(0, 28), rcym=(0, 119), taiko=(0, 116), bdrum=(8, 116), wood=(0, 115), cast=(8, 115), kit=(128, 48), cym=(128, 58), celli=(40, 49), pan=(0, 75))


def filt(x, f, k, o=2): return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)


def _var(n):
    b = [n & 127]; n >>= 7
    while n: b.insert(0, n & 127 | 128); n >>= 7
    return bytes(b)


def play(ins, notes, dur, cc=()):
    """ноти [(початок, тривалість, висота, сила 0…1)] одним інструментом -> масив (n, 2), завдовжки dur секунд. cc — [(час, номер, значення)]"""
    notes = [(t, d, m + OCT.get(ins, 0) + (12 * max(0, math.ceil((86 - m) / 12)) if ins == 'glock' else 0), v) for t, d, m, v in notes]; bank, prog = INS[ins]; ch = 9 if bank == 128 else 0; ev = []; tk = lambda t: int(round(t * 1000))
    if bank < 128: ev += [(0, 0, bytes([0xB0 | ch, 0, bank & 127])), (0, 0, bytes([0xB0 | ch, 32, 0]))]
    ev += [(0, 1, bytes([0xC0 | ch, prog])), (0, 1, bytes([0xB0 | ch, 91, 0])), (0, 1, bytes([0xB0 | ch, 93, 0]))]
    for t, n, v in cc: ev.append((tk(t), 2, bytes([0xB0 | ch, n, int(v)])))
    for t, d, m, v in notes:
        t = max(0, t); k = int(np.clip(round(v * 127), 1, 127)); ev += [(tk(t) + 5, 4, bytes([0x90 | ch, int(m), k])), (tk(t + d) + 5, 3, bytes([0x80 | ch, int(m), 0]))]
    ev.sort(key=lambda e: (e[0], e[1])); tr = b'\0\xff\x51\x03' + struct.pack('>I', 500000)[1:]; last = 0      # 500 тіків на чверть по 0,5 с: тік = 1 мс
    for t, _, b in ev: tr += _var(t - last) + b; last = t
    tr += _var(max(0, tk(dur) - last)) + b'\xff\x2f\0'; d = tempfile.mkdtemp(); mid, wav = d + '/a.mid', d + '/a.wav'
    open(mid, 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, 500) + b'MTrk' + struct.pack('>I', len(tr)) + tr)
    subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '.6', '-r', str(SR), '-O', 'float', '-T', 'wav', '-F', wav, '-o', 'synth.midi-bank-select=gs', FL if ins in STEREO else SF, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _, x = wavfile.read(wav); os.remove(mid); os.remove(wav); os.rmdir(d); x = x.astype(np.float64); n = int(dur * SR); o = np.zeros((n, 2)); k = min(n, len(x)); o[:k] = x[:k]; return o


def hall(sec, seed, bright=1., pre=.02):
    """імпульс справжньої зали: рідкі ранні відбиття, далі густий хвіст; низ звучить довше за верх; вуха чують різне"""
    r = np.random.default_rng(seed); n = int((sec * 1.15 + pre) * SR); t = np.arange(n) / SR; o = np.zeros((n, 2))
    for c in (0, 1):
        for lo, hi, rt, a in ((90, 250, 1.0, .75), (250, 700, 1.05, 1.0), (700, 2000, .92, .95), (2000, 4800, .62, .62 * bright), (4800, 12000, .33, .40 * bright)): o[:, c] += filt(r.standard_normal(n), [lo, hi], 'bandpass') * np.exp(-6.9 * np.maximum(0, t - pre) / (sec * rt)) * a * np.clip((t - pre) / .05, 0, 1)
        for k in range(14): d = pre * .5 + .006 + .075 * r.random() ** 1.3; i = int(d * SR); o[i:i + 3, c] += r.choice((-1, 1)) * np.array((.5, 1, .5)) * 3.2 * math.exp(-d * 18)
    return o / np.sqrt((o ** 2).sum(0))


def conv(x, ir):
    n = len(x) + len(ir) - 1; m = 1 << int(math.ceil(math.log2(n))); return np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)[:n]


def place(x, pan=0., width=1., near=1.):
    """місце в просторі: напрям — різницею гучності, часу й верхів між вухами; near 0…1 — близько чи далеко (далеке глухіше)"""
    m, s = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width; a = (pan + 1) * math.pi / 4; o = np.zeros_like(x)
    for c, g in ((0, math.cos(a)), (1, math.sin(a))):
        d = int(max(0, (pan if c == 0 else -pan)) * .00062 * SR); y = np.roll(m, d) if d else m; sh = max(0, pan if c == 0 else -pan)
        if sh > .05: y = y * (1 - .55 * sh) + filt(y, 2600 - 1500 * sh, 'lowpass', 1) * .55 * sh
        o[:, c] = y * g * 1.414 + (s if c == 0 else -s) * (1 - .6 * abs(pan))
    return o if near > .97 else o * (.35 + .65 * near) + filt(o, 1200 + 9000 * near ** 2, 'lowpass', 1) * (.65 - .65 * near)


def rms(x): return float(np.sqrt((x ** 2).mean()) + 1e-12)
