#!/bin/bash
# «Перша зоря на Святвечір»: the panorama (once), then all frames (render.py, 2 workers; frames already made are kept)
set -e
cd "$(dirname "$0")/../.."
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
mkdir -p work/winter_sun; for n in kyiv kyiv_w kyiv75 kyiv75_w; do [ -f work/winter_sun/$n.npy ] || python3 -c "import numpy as np; np.save(\"work/winter_sun/$n.npy\", np.zeros((8,8,3),np.float32))"; done
[ -f work/firststar/pano.npz ] || python3 scenes/firststar/land.py
python3 scenes/firststar/render.py 2
