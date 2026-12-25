#!/bin/bash
# «Скільки ми пролетіли за 2026 рік»: the maps (once), then all frames (frames already made are kept)
set -e
cd "$(dirname "$0")/../.."
S=scenes/year2026; K=work/year2026
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
mkdir -p $K; [ -f $K/starmap8k.npy ] || python3 $S/prep.py starmap      # NASA Deep Star Maps 2020 (~130 MB)
[ -f $K/noise3.npy ] || python3 $S/prep.py noise3
[ -f $K/day0.npy ] || python3 $S/prep.py day
[ -f $K/night0.npy ] || python3 $S/prep.py night
[ -f $K/gal_env.npy ] || python3 $S/prep.py galaxy
[ -f $K/sky.npy ] || python3 $S/prep.py sky
[ -f $K/cloud0.npy ] || (cd $S && python3 cloudgen.py)
[ -f $K/gals.npz ] || (cd $S && python3 sprites.py)
NUMBA_NUM_THREADS=2 python3 $S/render.py 2
