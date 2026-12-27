# Складання кадрів у міру готовності 3D-сцен (python3 scenes/birthvideo/run_queue.py), тоді — build.sh
import os, sys, time, math, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import rig as G
def ready(n):
    a, b = (47.2, 52.75) if n == 'house' else G.span(n); return all(os.path.exists(f'work/birthvideo/exr/{n}/f_{f:05d}.exr') for f in range(math.floor(a * 30), math.ceil(b * 30) + 1))
S = [s[0] for s in G.SHOTS[:-1]]; done = {'map'}; left = set(range(0, int(G.DUR * 30)))
while True:
    for n in S:
        if n not in done and ready(n): done.add(n)
    todo = [f for f in range(int(G.DUR * 30)) if not os.path.exists(f'work/birthvideo/frames/f_{f:05d}.jpg') and all(n in done or not (G.span(n)[0] <= f / 30 + .04 and f / 30 - .04 <= G.span(n)[1]) for n in S)]
    if todo:
        a = todo[0]; b = a
        while b + 1 in set(todo) and b - a < 45: b += 1
        subprocess.run(['nice', '-n', '10', sys.executable, 'scenes/birthvideo/film.py', 'range', str(a / 30), str((b + 1) / 30)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif len(done) == len(S): break
    else: time.sleep(15)
print('QUEUE DONE', flush=True)
