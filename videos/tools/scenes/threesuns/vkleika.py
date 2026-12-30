# Вклейка «Простягніть руку й розставте пальці» (voice_rozstavte.mp3) замість «…розчепірте…» -> voice_fix.mp3 (тривалість та сама)
import os, subprocess, numpy as np, imageio_ffmpeg; H = os.path.dirname(os.path.abspath(__file__)); FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 44100
def rd(p, af='anull'): return np.frombuffer(subprocess.run([FF, '-loglevel', 'error', '-i', os.path.join(H, p), '-af', af, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
o = rd('voice_raw.mp3'); T = 1.03; n = rd('voice_rozstavte.mp3', f'atrim=0.03:2.76,asetpts=PTS-STARTPTS,atempo={T}'); f = int(.02 * SR); w = np.linspace(0, 1, f); n[:f] *= w; n[-3 * f:] *= np.linspace(1, 0, 3 * f)
a, b = int(29.55 * SR), int(32.42 * SR)      # тут в обох місцях тиша
r = o.copy(); e = o[a:b].copy(); g = np.zeros(b - a, np.float32); g[:f] = 1 - w; g[-f:] = w; r[a:b] = e * g; s = int((29.74 - (.07 - .03) / T) * SR); r[s:s + len(n)] += n
print('кінець вклейки', (s + len(n)) / SR, 'піки', abs(r).max(), len(r) / SR); subprocess.run([FF, '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '320k', os.path.join(H, 'voice_fix.mp3')], input=r.astype(np.float32).tobytes(), check=True)
