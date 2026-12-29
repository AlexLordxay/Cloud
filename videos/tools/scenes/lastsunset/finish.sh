#!/bin/bash
# решта кадрів після польоту й Blender: перехід і світанок з орбіти, ранок на Говерлі (готові пропускаються)
cd "$(dirname "$0")/../.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1; F=scenes/lastsunset/film.py; K=work/lastsunset
while pgrep -f "film.py range 21.9 37.9" >/dev/null; do sleep 3; done
[ -d $K/frames_y ] || { mkdir -p $K/frames_y; for f in $(seq 1104 1137); do p=$K/frames/f_0$f.jpg; [ -f $p ] && mv $p $K/frames_y/; done; }
python3 $F range 36.8 40.1 > $K/r3.log 2>&1
while [ ! -f $K/still/d_sun2.exr ] || pgrep -f "svitanok.py flag" >/dev/null || ! grep -q DAWN_OK $K/rdawn.log; do sleep 3; done
python3 $F range 40.1 44.8 > $K/r4.log 2>&1 & python3 $F range 44.8 49.55 > $K/r5.log 2>&1 & wait; echo FINISH_OK
