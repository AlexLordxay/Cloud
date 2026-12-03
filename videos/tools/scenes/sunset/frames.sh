#!/bin/bash
# «Найраніший захід»: the town sprite (once), then all frames (render.py, 2 workers; frames already made are kept).
# Needs work/sun_imagine (scenes/sun_imagine/textures.py) and the Kyiv maps of winter_sun (or the 8x8 stand-ins:
# the shots here never come close enough to use them).
set -e
cd "$(dirname "$0")/../.."
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
mkdir -p work/winter_sun
for n in kyiv kyiv_w kyiv75 kyiv75_w; do
  [ -f work/winter_sun/$n.npy ] || python3 -c "import numpy as np; np.save('work/winter_sun/$n.npy', np.zeros((8,8,3),np.uint8))"
done
[ -f work/sunset/town.npy ] || python3 scenes/sunset/town.py
NUMBA_NUM_THREADS=2 python3 scenes/sunset/render.py 2
