# Складання кадрів у міру готовності 3D-сцен (python3 scenes/birthvideo/run_queue.py [потоків]), тоді — build.sh
import os, sys, time, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import cut12 as K
N = int(K.DUR * 30); J = int(sys.argv[1]) if len(sys.argv) > 1 else 1; out = lambda f: f'work/birthvideo/frames/f_{f:05d}.jpg'; run = {}
while True:
    run = {p: r for p, r in run.items() if p.poll() is None}; busy = {f for r in run.values() for f in r}
    left = [f for f in range(N) if not os.path.exists(out(f))]
    if not left and not run: break
    todo = [f for f in left if f not in busy and all(os.path.exists(q) for q in K.need(f / 30))]
    while todo and len(run) < J:
        a = todo[0]; b = a; S = set(todo)
        while b + 1 in S and b - a < 40: b += 1
        run[subprocess.Popen(['nice', '-n', '6', sys.executable, 'scenes/birthvideo/film.py', 'range', str(a / 30), str((b + 1) / 30)], stdout=subprocess.DEVNULL, stderr=open('work/birthvideo/film_err.log', 'a'))] = range(a, b + 1); todo = [f for f in todo if f > b]
    time.sleep(6)
print('QUEUE DONE', flush=True)
