# спектрограми фрагментів голосу: spec.py out.png scene/file.mp3:t0:t1 …
import sys, os, subprocess, numpy as np, cv2, imageio_ffmpeg
SR = 16000; FF = imageio_ffmpeg.get_ffmpeg_exe()
def load(p, sr=SR): r = subprocess.run([FF, '-loglevel', 'error', '-i', p, '-f', 's16le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, np.int16).astype(np.float32) / 32768
def spec(a, t0, t1, w=1700, h=250):
    x = a[int(t0 * SR):int(t1 * SR)]; n = 400; hop = max(1, len(x) // w); X = np.pad(x, (n // 2, n)); F = np.stack([np.abs(np.fft.rfft(X[i:i + n] * np.hanning(n), 1024)) for i in range(0, len(x), hop)], 1); S = 20 * np.log10(F[:360] + 1e-5); S = np.clip((S + 45) / 65, 0, 1); im = cv2.applyColorMap((cv2.resize(S[::-1], (w, h)) * 255).astype(np.uint8), cv2.COLORMAP_INFERNO); e = np.sqrt(np.convolve(x ** 2, np.ones(160) / 160, 'same')); e = e / (e.max() + 1e-9)
    for i in range(w - 1): cv2.line(im, (i, h - 1 - int(e[min(len(e) - 1, i * len(e) // w)] * 80)), (i + 1, h - 1 - int(e[min(len(e) - 1, (i + 1) * len(e) // w)] * 80)), (0, 255, 0), 1)
    st = .05 if t1 - t0 < 3.2 else .1
    for k in range(int(np.ceil(t0 / st)), int(t1 / st) + 1): t = k * st; q = int((t - t0) / (t1 - t0) * w); mj = k % (2 if st == .05 else 5) == 0; cv2.line(im, (q, 0), (q, 14 if mj else 6), (255, 255, 255), 1); mj and cv2.putText(im, f'{t:.2f}'.rstrip('0'), (q + 2, 13), 0, .38, (255, 255, 255), 1)
    return im
if __name__ == '__main__':
    r = []
    for a in sys.argv[2:]: f, t0, t1 = a.rsplit(':', 2); r += [spec(load(f), float(t0), float(t1)), np.full((6, 1700, 3), 90, np.uint8)]
    cv2.imwrite(sys.argv[1], np.vstack(r))
