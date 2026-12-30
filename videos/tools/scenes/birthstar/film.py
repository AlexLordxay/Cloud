# «Зоря твого дня народження»: увесь фільм по секундах голосу. З videos/tools:
#   python3 scenes/birthstar/film.py t1 t2 …       проби -> work/birthstar/test/
#   python3 scenes/birthstar/film.py range t0 t1   кадри -> work/birthstar/frames (готові пропускаються)
import os, sys, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, q) for q in (os.path.join(HERE, '..', 'year2026'), HERE)]; import eng as E; from eng import sm; K = os.path.join(HERE, '..', '..', 'work', 'birthstar')
def sc(m, n): return lambda t: getattr(__import__(m), n)(t)
XF = .40; S = [(-1, 3.95, sc('zemlia', 'hook')), (3.95, 10.62, sc('shliakh', 'flight')), (10.62, 15.0, sc('zori', 'altair')), (15.0, 19.05, sc('zori', 'vega')), (19.05, 22.7, sc('zori', 'pollux')), (22.7, 26.0, sc('zori', 'arcturus')), (26.0, 28.95, sc('zori', 'capella')), (28.95, 30.95, sc('zemlia', 'over')), (30.95, 33.6, sc('shliakh', 'sun')), (33.6, 36.55, sc('shliakh', 'dawn')), (36.55, 70, sc('zemlia', 'fin'))]
def frame(t):
    for i, (a, b, f) in enumerate(S):
        if a <= t < b:
            for j, e in ((i - 1, a), (i + 1, b)):
                if 0 <= j < len(S) and abs(t - e) < XF / 2:
                    w = sm((t - e) / XF + .5); (p, l1), (q, l2) = (S[j][2](t), f(t)) if j < i else (f(t), S[j][2](t)); return np.clip(p ** 2.2 * (1 - w) + q ** 2.2 * w, 0, 1) ** (1 / 2.2), {**l1, **l2}
            return f(t)
def write(t, d, q=95):
    i, L = frame(t); i = E.to_u8(i)[..., ::-1]; f = int(round(t * 30)); os.makedirs(d, exist_ok=True); l = os.path.join(K, 'lab'); os.makedirs(l, exist_ok=True); json.dump(L, open(os.path.join(l, f'{f:05d}.json'), 'w')); cv2.imwrite(os.path.join(d, f'f_{f:05d}.jpg'), i, [1, q]); return i
if __name__ == '__main__':
    if sys.argv[1] == 'range':
        d = os.path.join(K, 'frames')
        for f in range(int(round(float(sys.argv[2]) * 30)), int(round(float(sys.argv[3]) * 30))):
            if not os.path.exists(os.path.join(d, f'f_{f:05d}.jpg')): write(f / 30, d)
        print('ok', *sys.argv[2:])
    elif sys.argv[1] == 'sheet':
        a = []
        for t in map(float, sys.argv[3:]): i = cv2.resize(E.to_u8(frame(t)[0])[..., ::-1].copy(), (324, 576), interpolation=cv2.INTER_AREA); cv2.putText(i, f'{t}', (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
        n = 6; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])
    else: [write(float(t), os.path.join(K, 'test')) for t in sys.argv[1:]]
