# Перерахувати лише місця підписів у прольоті системою (без кадрів): python3 scenes/birthvideo/relabel.py
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import film as F, sysmap, cut12 as K
for f in range(113, 595):
    p = f'work/birthvideo/lab/{f:05d}.json'
    if os.path.exists(f'work/birthvideo/frames/f_{f:05d}.jpg'): json.dump(sysmap.labels(F.E, f / 30 - K.M0), open(p, 'w'))
