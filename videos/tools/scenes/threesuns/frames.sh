#!/bin/bash
# усі кадри (готові пропускаються): frames.sh [dol|rest]; dol — долина (потрібні dol_*.exr), rest — решта
cd "$(dirname "$0")/../.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1; K=work/threesuns; r() { python3 scenes/threesuns/film.py range $1 $2 >> $K/r.log 2>&1; }
if [ "$1" != rest ]; then (r 0 7.5) & (r 7.5 12.1; r 25.4 29.4; r 54.3 60.7) & wait; fi
if [ "$1" != dol ]; then (r 12.0 25.5; r 40.7 44.0) & (r 29.3 40.7) & (r 44.0 54.4) & wait; fi; echo FRAMES_OK
