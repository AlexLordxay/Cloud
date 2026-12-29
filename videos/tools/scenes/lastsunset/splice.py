# Виправлення часу заходу у voice_raw.mp3 без нових кредитів: числівники — з інших записів того самого голосу -> voice_fixed.wav (шкала часу та сама)
#   Луганськ 15:37 · Харків 15:43 · Дніпро 15:54 · Київ 16:03 · Сімферополь 16:12 · Одеса 16:19 · Львів 16:32 · Ужгород 16:44
import os, sys, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from spec import load
from scipy.io import wavfile; from scipy.signal import firwin2, fftconvolve
R = 44100; S = lambda n: os.path.join(HERE, '..', n); V = load(os.path.join(HERE, 'voice_raw.mp3'), R); C = {}
def lts(x): n = 4096; F = np.stack([np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n))) for i in range(0, len(x) - n, n)]); e = F.sum(1); return np.sqrt((F[e > np.percentile(e, 45)] ** 2).mean(0))
def donor(n):
    """запис-донор із тембром, підігнаним до основного (плавна корекція спектра)"""
    if n not in C:
        x = load(S(n), R); f = np.fft.rfftfreq(4096, 1 / R); a, b = lts(V), lts(x); c = np.array([0, 90, 180, 350, 700, 1400, 2800, 5000, 8000, 12000, 16000, 22050.]); g = []
        for q in c: k = (f > q / 1.5) & (f < max(q, 60) * 1.5); g.append(np.clip(np.sqrt((a[k] ** 2).mean() / (b[k] ** 2).mean()), .6, 1.7))
        h = firwin2(1025, c / 22050, g); C[n] = fftconvolve(x, h, 'same'); print('донор', n, 'корекція', np.round(g, 2))
    return C[n]
def cut(x, a, b, fi=.004, fo=.006): y = x[int(a * R):int(b * R)].copy(); n, m = int(fi * R), int(fo * R); y[:n] *= np.linspace(0, 1, n); y[-m:] *= np.linspace(1, 0, m); return y
def pk(x): e = np.sqrt(np.convolve(x ** 2, np.ones(int(.03 * R)) / int(.03 * R), 'same')); return float(e.max())
FS, WS, Z13, HL = 'firststar/voice_raw.mp3', 'winter_sun/voice_raw.mp3', 'zodiac13/voice_all.mp3', 'howlong/voice.mp3'
o = V.copy()
def put(t_cut, t_end, parts, gap=0.0):
    """замінити V[t_cut:t_end] на частини; t_end — початок наступної фрази; parts: (запис, від, до, рівень гучності піка)"""
    i = int(t_cut * R); n = int(.006 * R); o[i - n:i] *= np.linspace(1, 0, n); o[i:int(t_end * R)] = 0; p = i + int(gap * R)
    for x, a, b, lv in parts: y = cut(x, a, b); y = y * (lv / pk(y)) if lv else y; o[p:p + len(y)] += y; p += len(y)
    print(f'{t_cut:.2f}: кінець {p / R:.2f}, наступна фраза {t_end:.2f}')
if __name__ == '__main__':
    lv = lambda a, b: pk(V[int(a * R):int(b * R)])
    put(10.098, 10.86, [(donor(FS), 51.815, 52.24, max(lv(10.1, 10.5) * 1.0, .026))])                     # тридцять | сім
    put(17.985, 18.88, [(donor(WS), 25.395, 25.70, lv(17.75, 17.92) * .80)], .035)                           # сорок | три
    put(21.050, 21.96, [(V, 32.108, 32.80, None)], .0)                                                     # п'ятдесят | чотири
    put(23.690, 24.48, [(donor(WS), 25.395, 25.70, lv(23.42, 23.62) * .85)], .030)                           # нуль | три
    put(26.290, 27.38, [(donor(Z13), 1.462, 2.36, lv(26.3, 26.7) * 1.02)], .0)                              # шістнадцята | дванадцять
    put(28.990, 30.20, [(donor(HL), 30.062, 30.635, lv(29.05, 29.3) * .98), (V, 26.690, 27.12, None)], .0)   # шістнадцята | дев'ят-на-дцять
    put(32.105, 33.02, [(donor(FS), 49.115, 49.50, lv(32.2, 32.6) * 1.0)], .0)                              # тридцять | дві
    put(36.185, 37.10, [(V, 17.978, 18.70, None)], .0)                                                     # сорок | чотири
    wavfile.write(os.path.join(HERE, 'voice_fixed.wav'), R, (np.clip(o, -1, 1) * 32767).astype(np.int16))
