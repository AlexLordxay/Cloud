import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from spec import load, SR; import numpy as np
for f in sys.argv[1:]:
    a = load(f); e = np.sqrt(np.convolve(a ** 2, np.ones(320) / 320, 'same')[::160]); q = e < e.max() * .03; i = 0; o = []
    while i < len(q):
        j = i
        while j < len(q) and q[j] == q[i]: j += 1
        if not q[i] and (o and i * .01 - o[-1][1] < .13): o[-1][1] = round(j * .01, 2)
        elif not q[i]: o.append([round(i * .01, 2), round(j * .01, 2)])
        i = j
    print(f, round(len(a) / SR, 2), o)
