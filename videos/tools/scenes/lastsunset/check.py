# перевірка кадрів: усі на місці, нема чорних/битих, нема ривків (стрибок різниці сусідніх кадрів)
import sys, os, numpy as np, cv2; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'lastsunset', 'frames'); a, b = int(sys.argv[1]), int(sys.argv[2]); p = None; d = []; bad = []
for f in range(a, b):
    i = cv2.imread(os.path.join(D, f'f_{f:05d}.jpg'), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    if i is None: bad.append(f); p = None; d.append(0); continue
    i = i.astype(np.float32); d.append(0 if p is None else float(np.abs(i - p).mean())); p = i
d = np.array(d); m = np.array([np.median(d[max(0, k - 4):k + 5]) for k in range(len(d))]); s = [(a + k, round(float(d[k]), 2), round(float(m[k]), 2)) for k in range(1, len(d)) if d[k] > 1.8 * m[k] + .5]; print('нема:', bad, '| стрибки:', s, '| середня різниця', round(float(d.mean()), 2))
