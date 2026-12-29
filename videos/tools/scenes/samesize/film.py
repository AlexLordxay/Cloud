# «Збіг, у який важко повірити»: увесь фільм по секундах голосу. З videos/tools:
#   python3 scenes/samesize/film.py t1 t2 …       проби -> work/samesize/test/
#   python3 scenes/samesize/film.py range t0 t1   кадри -> work/samesize/frames (готові пропускаються)
import os, sys, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from ecl import E, K, sm
def sc(m, n): return lambda t: getattr(__import__(m), n)(t)
XF = .42; S = [(-1, 3.85, sc('ecl', 'hook')), (3.85, 7.78, sc('kosmos', 'moons')), (7.78, 11.72, sc('kosmos', 'flight')), (11.72, 17.15, sc('tin', 'orbit')), (17.15, 24.45, sc('mars', 'mars')), (24.45, 26.72, sc('pandora', 'near')), (26.72, 28.38, sc('pandora', 'transit')), (28.38, 30.35, sc('pandora', 'close')), (30.35, 36.5, sc('kosmos', 'earthrise')), (36.5, 41.6, sc('ecl', 'ring')), (41.6, 47.75, sc('tin', 'run')), (47.75, 70, sc('more', 'more'))]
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
