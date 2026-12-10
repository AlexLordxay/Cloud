# «Великий фільтр» — renders the animated step pictures ahead of the video (icons3d.py), tone-mapped PNG:
#   work/fermi2/icons/big_<i>_<frame>.png   S=BIG, 30 fps, while step i is shown large (video frames)
#   work/fermi2/icons/sm_<i>_<t*10>.png     S=SM, 10 fps, the small round windows (video time * 10)
# Each picture's own clock is the video time minus its start (STEP_T), so big and small move the same way.
#   python3 icons_cache.py [workers]
import os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'work', 'fermi2', 'icons')
BIG, SM = 720, 240
# the video time each step is named (voice + 0.3 s)
STEP_T = [33.16, 35.25, 37.78, 39.48, 41.01, 42.93, 44.92]
BIG_WIN = [(STEP_T[i] - 0.5, (STEP_T[i + 1] if i < 6 else 47.4) + 0.2) for i in range(7)]
# small windows are needed: from the step's arrival in the ladder to 50.8; the timeline (3, 4: 50 - 72.6); the recap 72 - 83
SM_WIN = {i: [(STEP_T[i] + 0.8, 51.0), (71.8, 83.2)] + ([(50.0, 72.6)] if i in (2, 3) else []) for i in range(7)}

def jobs():
    out = []
    for i in range(7):
        a, b = BIG_WIN[i]
        for f in range(int(a * 30), int(b * 30) + 1): out.append(('big', i, f))
        ks = set()
        for a, b in SM_WIN[i]: ks |= set(range(int(a * 10), int(b * 10) + 1))
        for k in sorted(ks): out.append(('sm', i, k))
    return out

def run(job):
    import icons3d, r3d
    kind, i, n = job
    t = (n / 30 if kind == 'big' else n / 10)
    p = os.path.join(OUT, f'{kind}_{i}_{n:05d}.png')
    if os.path.exists(p): return
    im = icons3d.ICONS[i](t - STEP_T[i] + 2.0, BIG if kind == 'big' else SM)
    Image.fromarray((r3d.tone(im) * 255 + 0.5).astype(np.uint8)).save(p, compress_level=1)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    js = jobs()
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p:
        for n, _ in enumerate(p.imap_unordered(run, js, chunksize=2)):
            if n % 200 == 0: print(n, '/', len(js), flush=True)
    print('done', len(js))
