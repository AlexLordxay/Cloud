#!/bin/bash
# усі кадри (три процеси по дві нитки, готові пропускаються)
cd "$(dirname "$0")/../.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1; F=scenes/samesize/film.py; K=work/samesize
python3 $F range 0 17.0 > $K/r1.log 2>&1 & python3 $F range 17.0 34.0 > $K/r2.log 2>&1 & python3 $F range 34.0 55.85 > $K/r3.log 2>&1 & wait; echo FRAMES_OK
