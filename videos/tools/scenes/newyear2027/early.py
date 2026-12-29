# Версія для публікації до свята (правки автора 29.12: без «без жодного пострілу», «З прийдешнім» замість «З Новим»): перші 8,0 с картинки -> 4,4 с, решта на 3,6 с раніше (29.12: пауза після «з вікна» 1,27 -> 0,6 с); голос — вирізки з voice_raw.mp3
#   python3 scenes/newyear2027/early.py  -> work/newyear2027/early/{f_*.jpg, voice.wav, music.wav, sfx.wav}   (спершу compose.py, audio.js, sfx.py)
import os, subprocess, numpy as np, imageio_ffmpeg
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__)); WK = os.path.join(HERE, '..', '..', 'work', 'newyear2027'); OUT = os.path.join(WK, 'early'); os.makedirs(OUT, exist_ok=True); D, DUR, S0, T1, T2 = 3.6, 75.0, 2.0, 2.8, 4.4
def src(t):      # час нового ролика -> час старого
    if t >= T2: return t + D
    if t <= T1: return S0 * t
    u = t - T1; return S0 * T1 + S0 * u + (1 - S0) * u * u / (2 * (T2 - T1))
for f in range(round(DUR * 30)):
    a = os.path.join('..', 'out', 'f_%05d.jpg' % min(2357, round(src(f / 30) * 30))); p = os.path.join(OUT, 'f_%05d.jpg' % f)
    if os.path.lexists(p): os.unlink(p)
    os.symlink(a, p)
R = 44100; raw = np.frombuffer(subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', os.path.join(HERE, 'voice_raw.mp3'), '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); v = np.zeros(int((DUR + 1) * R), np.float32)
for a, b, at in ((0.0, 2.58, .50), (6.22, 7.30, 3.16)) + tuple((a, b, at - D) for a, b, at in ((7.42, 28.55, 8.17), (28.72, 40.55, 29.87), (40.72, 47.58, 42.37), (47.65, 54.0, 49.85), (54.2, 65.0, 56.95), (65.15, 69.45, 68.35))):
    x = raw[int(a * R):int(b * R)].copy(); n, m = int(.02 * R), int(.04 * R); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); i = int(at * R); v[i:i + len(x)] += x
v = sosfilt(butter(2, 70, 'highpass', fs=R, output='sos'), v); wavfile.write(OUT + '/voice.wav', R, (np.clip(np.stack([v, v], 1), -1, 1) * 32767).astype(np.int16))
for n in ('music', 'sfx'): sr, x = wavfile.read(f'{WK}/{n}.wav'); x = x[int(D * sr):].astype(float); k = int(.5 * sr); x[:k] *= np.linspace(0, 1, k)[:, None]; wavfile.write(f'{OUT}/{n}.wav', sr, x.astype(np.int16))
print('ok')
