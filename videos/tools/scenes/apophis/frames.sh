#!/bin/bash
# «Апофіс»: the Earth maps (once), then all frames (render.py, 2 workers; frames already made are kept)
set -e
cd "$(dirname "$0")/../.."
[ -f work/sun_imagine/day.npy ] || python3 scenes/sun_imagine/textures.py
python3 scenes/apophis/render.py 2
