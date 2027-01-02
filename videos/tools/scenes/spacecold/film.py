# «Справжній холод у космосі»: увесь фільм. З videos/tools:  film.py t1 t2 … (проби) | film.py range t0 t1 | film.py sheet out.jpg t…
import os, sys, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, q) for q in (os.path.join(HERE, '..', 'year2026'), HERE)]; import tlo, eng as E; from eng import sm; K = tlo.K
def sc(n): return lambda t: getattr(__import__('sceny'), n)(t)
S = [(-1, 10.32, sc('gachok')), (10.32, 12.42, sc('shlem')), (12.42, 18.95, sc('khurt')), (18.95, 23.88, sc('termos')), (23.88, 35.72, sc('teplo')), (35.72, 41.02, sc('noch')), (41.02, 47.12, sc('podykh')), (47.12, 50.25, sc('foto1')), (50.25, 55.18, sc('pult')), (55.18, 58.05, sc('kraplia')), (58.05, 59.98, sc('foto2')), (59.98, 67.2, sc('vody')), (67.2, 90, sc('nich'))]; XF = .36
def frame(t):
    for i, (a, b, f) in enumerate(S):
        if a <= t < b:
            for j, e in ((i - 1, a), (i + 1, b)):
                if 0 <= j < len(S) and abs(t - e) < XF / 2:
                    w = sm((t - e) / XF + .5); (p, l1), (q, l2) = (S[j][2](t), f(t)) if j < i else (f(t), S[j][2](t)); return np.clip(p ** 2.2 * (1 - w) + q ** 2.2 * w, 0, 1) ** (1 / 2.2), {}
            return f(t)
def write(t, d, q=95): i = E.to_u8(frame(t)[0])[..., ::-1]; os.makedirs(d, exist_ok=True); p = os.path.join(d, f'f_{int(round(t * 30)):05d}.jpg'); cv2.imwrite(p + '.tmp.jpg', i, [1, q]); os.replace(p + '.tmp.jpg', p)
if __name__ == '__main__':
    if sys.argv[1] == 'range':
        d = os.path.join(K, 'frames')
        for f in range(int(round(float(sys.argv[2]) * 30)), int(round(float(sys.argv[3]) * 30))):
            if not os.path.exists(os.path.join(d, f'f_{f:05d}.jpg')): write(f / 30, d)
        print('FILM_OK', *sys.argv[2:])
    elif sys.argv[1] == 'sheet':
        a = []
        for t in map(float, sys.argv[3:]): i = cv2.resize(E.to_u8(frame(t)[0])[..., ::-1].copy(), (378, 672), interpolation=cv2.INTER_AREA); cv2.putText(i, f'{t}', (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
        n = 6; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])
    else: [write(float(t), os.path.join(K, 'test')) for t in sys.argv[1:]]
