# Корона Сонця зі справжнього знімка повного затемнення 21.08.2017 (NASA / Aubrey Gemignani, NHQ201708210100) -> work/samesize/corona.npy
#   полярна карта (кут × радіус у радіусах Сонця, логарифмічно 1…9): структура променів зі знімка, спад яскравості — фізичний; пересвічене біля краю добудовано вздовж променів
import os, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'samesize'); NT, NR, RM = 4096, 1024, 9.0
def disc(g):
    """центр і радіус темного диска: точки найкрутішого краю + коло найменших квадратів"""
    h, w = g.shape; m = (cv2.GaussianBlur(g, (0, 0), 6) < 60).astype(np.uint8); n, L, s, c = cv2.connectedComponentsWithStats(m); k = max((i for i in range(1, n) if 200 < s[i, 2] < 1500 and abs(s[i, 2] - s[i, 3]) < 80), key=lambda i: s[i, 4]); cx, cy = c[k]; r0 = s[k, 2] / 2; P = []
    for a in np.linspace(0, 2 * np.pi, 720, endpoint=False):
        r = np.arange(r0 * .85, r0 * 1.15, .5); v = cv2.remap(g, (cx + r * np.cos(a)).astype(np.float32)[None], (cy + r * np.sin(a)).astype(np.float32)[None], 1)[0].astype(float); i = np.argmax(np.gradient(v)); P.append((cx + r[i] * np.cos(a), cy + r[i] * np.sin(a)))
    P = np.array(P); A = np.c_[2 * P, np.ones(len(P))]; q = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]; return q[0], q[1], float(np.sqrt(q[2] + q[0] ** 2 + q[1] ** 2))
if __name__ == '__main__':
    im = cv2.imread(os.path.join(K, 'src', 'NHQ201708210100.tif')); g = im.max(2); cx, cy, rm = disc(g); print('диск', round(cx, 1), round(cy, 1), round(rm, 1)); rs = rm / 1.029      # Місяць тоді був на 2,9% ширший за Сонце
    lin = (g.astype(np.float32) / 255) ** 2.2; th = np.linspace(0, 2 * np.pi, NT, endpoint=False); r = np.exp(np.linspace(0, np.log(RM), NR)); X = (cx + rs * r[None] * np.cos(th)[:, None]).astype(np.float32); Y = (cy + rs * r[None] * np.sin(th)[:, None]).astype(np.float32); P = cv2.remap(cv2.GaussianBlur(lin, (0, 0), 1.2), X, Y, cv2.INTER_CUBIC, borderValue=-1); h, w = g.shape; ok = (X > 6) & (X < w - 7) & (Y > 6) & (Y < h - 7) & (r[None] > 1.045) & (r[None] < 2.12); sat = P > .72; ok &= ~cv2.dilate(sat.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    L = np.log(np.maximum(P - .0035, 1e-4)); mu = np.array([np.median(L[ok[:, j], j]) if ok[:, j].sum() > NT * .25 else np.nan for j in range(NR)]); j0, j1 = np.nonzero(np.isfinite(mu))[0][[0, -1]]; mu = np.interp(np.arange(NR), np.arange(NR)[np.isfinite(mu)], mu[np.isfinite(mu)]); S = np.where(ok, L - mu, np.nan); print('радіуси з даними', round(r[j0], 2), round(r[j1], 2))
    # там, де знімок пересвічений або скінчився, структуру тягнемо вздовж променя
    J0 = int(np.searchsorted(r, 1.24))
    for t in range(NT):
        v = S[t]; i = np.nonzero(np.isfinite(v))[0]
        if len(i): a, b = max(i[0], J0) + 6, i[-1] - 4; v[:a] = np.nan; v[0] = np.nanmedian(v[a:a + 40]) * .55; v[b + 1:] = np.nanmedian(v[max(a, b - 60):b + 1]) * np.exp(-np.arange(NR - b - 1) / 230.); S[t] = np.interp(np.arange(NR), np.nonzero(np.isfinite(v))[0], v[np.isfinite(v)])
        else: S[t] = 0
    S = np.clip(S, -2.2, 2.2); wrap = lambda a, p: np.concatenate([a[-p:], a, a[:p]], 0); bl = lambda a, st, sr: cv2.GaussianBlur(wrap(a.astype(np.float32), 200), (0, 0), sigmaX=sr, sigmaY=st)[200:-200]; S = bl(S, 1.2, 3.0); soft = bl(S, 26, 30); w = np.clip((r[None] - 1.75) / .42, 0, 1); w = w * w * (3 - 2 * w); S = S * (1 - w) + soft * w; base = bl(S, 40, 14); det = S - base; hi = np.clip((r[None] - 1.10) / .16, 0, 1); det = det * hi
    # тонкі волокна: шум за кутом, витягнутий уздовж радіуса, біля полюсів — віялом
    rng = np.random.default_rng(5); F = np.zeros((NT, NR), np.float32); lr = np.log(r)
    for q, (n, a, sr) in enumerate(((180, .10, 160), (420, .10, 110), (900, .08, 80), (1800, .05, 60))): z = rng.standard_normal((n, NR)).astype(np.float32); z = cv2.GaussianBlur(z, (0, 0), sigmaX=sr, sigmaY=.8); z /= z.std(); F += a * cv2.resize(np.concatenate([z, z[:1]], 0), (NR, NT + NT // n), interpolation=cv2.INTER_CUBIC)[:NT]
    F *= np.clip((lr[None] + .02) / .10, 0, 1); M = base * 1.05 + det * 1.9 + F * (.65 + .5 * np.clip(base, -.5, 1)); np.save(os.path.join(K, 'corona.npy'), M.astype(np.float32)); np.save(os.path.join(K, 'corona_mu.npy'), mu.astype(np.float32))
