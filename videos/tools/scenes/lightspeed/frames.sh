#!/bin/bash
# «Швидкість світла»: all frames (render.py, 2 workers; frames already made are kept). Needs work/sun_imagine
# (scenes/sun_imagine/textures.py), the site recordings below, the town of «Найраніший захід» (scenes/sunset/town.py) for the last shot.
set -e
cd "$(dirname "$0")/../.."
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
mkdir -p work/winter_sun
for n in kyiv kyiv_w kyiv75 kyiv75_w; do
  [ -f work/winter_sun/$n.npy ] || python3 -c "import numpy as np; np.save('work/winter_sun/$n.npy', np.zeros((8,8,3),np.uint8))"
done
[ -f work/sunset/town.npy ] || python3 scenes/sunset/town.py
# the site's Sun for 0–31 s: the cameras (render.py cams) → three recordings from the planetarium
python3 scenes/lightspeed/render.py cams
[ -d work/lightspeed_fly/frames ] || node rec.js lightspeed_fly video 0 14.0
[ -d work/lightspeed_flyb/frames ] || JUMP=1 node rec.js lightspeed_flyb video 10.0 14.0
[ -d work/lightspeed_wave/frames ] || JUMP=1 node rec.js lightspeed_wave video 13.5 31.3
NUMBA_NUM_THREADS=2 python3 scenes/lightspeed/render.py 2
