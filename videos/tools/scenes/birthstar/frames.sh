#!/bin/bash
# усі кадри (три процеси по дві нитки, готові пропускаються): frames.sh [zori|zemlia]; zori — космос, zemlia — кадри з краєвидом (потрібен hill.exr)
cd "$(dirname "$0")/../.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1; K=work/birthstar; r() { python3 scenes/birthstar/film.py range $1 $2 >> $K/r.log 2>&1; }
if [ "$1" != zemlia ]; then (r 0 2.2; r 4.2 13.6) & (r 13.6 22.6) & (r 22.6 28.7; r 31.2 36.3) & wait; fi
if [ "$1" != zori ]; then (r 2.2 4.2; r 28.7 31.2; r 36.3 37.0) & (r 37.0 41.2) & (r 41.2 45.5) & wait; fi; echo FRAMES_OK
