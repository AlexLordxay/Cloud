# Вклейки 28.12: «дайте оча́м» (fix1_raw; «Вимкніть світло» — з першого запису) і нове фінальне запитання (fix2_raw) у voice_raw.mp3 -> voice_fixed.mp3
import subprocess, numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); R = 48000; T = lambda t: int(t * R)
def rd(p): return np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
def act(x): n = 480; e = np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n) ** 2, 1)); i = np.where(e > 10 ** (-38 / 20))[0]; return i[0] * n, (i[-1] + 1) * n
def rms(x): e = np.mean(x[:len(x) // 480 * 480].reshape(-1, 480) ** 2, 1); return np.sqrt(e[e > 1e-4].mean())
def phrase(name, ref): f = rd(name); s, e = act(f); g = rms(ref) / rms(f[s:e]); seg = f[max(0, s - T(.10)):e + T(.15)] * g; k = T(.02); seg[:k] *= np.linspace(0, 1, k); seg[-k:] *= np.linspace(1, 0, k); print(name, 'дБ %.2f, мова %.2f с' % (20 * np.log10(g), (e - s) / R)); return seg
if __name__ == '__main__':
    a = rd('voice_raw.mp3'); A = a[:T(60.72)].copy(); k = T(.03); A[-k:] *= np.linspace(1, 0, k); p1 = phrase('fix1_raw.mp3', a[T(60.97):T(65.35)])
    # 28.12: у новій фразі чути «вімкніть» -> «Вимкніть світло,» узято з першого запису; «гляньте…» лишається на своєму місці
    n = rd('fix1_raw.mp3'); s0 = max(0, act(n)[0] - T(.10)); c = T(1.42) - s0; o1 = a[T(60.80):T(62.17)].copy(); k = T(.03); o1[:k] *= np.linspace(0, 1, k); o1[-k:] *= np.linspace(1, 0, k); r1 = p1[c:].copy(); r1[:k] *= np.linspace(0, 1, k); head = np.zeros(c, np.float32); m = min(c, len(o1)); head[:m] = o1[:m]; print('старий шматок %.2f с, місця %.2f с' % (len(o1) / R, c / R)); p1 = np.concatenate([head, r1]); p2 = phrase('fix2_raw.mp3', a[T(65.85):]); z = lambda t: np.zeros(T(t), np.float32); q = [A, z(.14), p1, z(.28), p2, z(.30)]; o = np.concatenate(q); at = np.cumsum([len(v) for v in q]) / R
    print('фраза 1 з %.2f, фраза 2 з %.2f, усього %.2f, пік %.2f' % (at[1] + .1, at[3] + .1, len(o) / R, abs(o).max())); subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', '192k', 'voice_fixed.mp3'], input=np.clip(o, -1, 1).astype(np.float32).tobytes(), check=True)
