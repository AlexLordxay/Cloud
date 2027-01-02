#!/bin/bash
# Земля й складання кадрів (після render3d.sh)
cd "$(dirname "$0")/../.."; T="python3 scenes/spacecold/tlo.py range"; F="python3 scenes/spacecold/film.py range"
$T gachok 0 10.6; $T shlem 10 12.7; $T noch 35.4 41.3; $T podykh 40.8 40.9; $T vody 59.7 67.5; $T termos 18.7 24.1; echo BG_OK
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1; $F 0 18.6 & $F 18.6 37.2 & $F 37.2 55.8 & $F 55.8 74.4 & wait; echo FRAMES_OK
