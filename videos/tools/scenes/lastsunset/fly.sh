#!/bin/bash
# політ за вечором (5,9…37,9 с): два процеси по дві нитки
cd "$(dirname "$0")/../.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1; F=scenes/lastsunset/film.py; K=work/lastsunset
nice -n 5 python3 $F range 5.9 21.9 > $K/r1.log 2>&1 & nice -n 5 python3 $F range 21.9 37.9 > $K/r2.log 2>&1 & wait
