#!/bin/bash
# «Гемініди»: the Earth maps and the three Carpathian plates (once), then all frames (render.py, 2 workers; frames
# already made are kept)
set -e
cd "$(dirname "$0")/../.."
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
for p in lake high moon; do
  [ -f work/geminids/plate_$p.npz ] || python3 scenes/geminids/land.py $p 1188 2112 2
done
python3 scenes/geminids/render.py 2
