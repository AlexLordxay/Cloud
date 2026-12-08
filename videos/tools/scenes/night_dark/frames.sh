#!/bin/bash
# «Чому вночі небо чорне»: the Milky Way map and the Carpathian lake plate (once, shared with «Гемініди»), then all
# frames (render.py, 3 workers; frames already made are kept)
set -e
cd "$(dirname "$0")/../.."
[ -f work/betelgeuse/mw_eq.npy ] || python3 scenes/betelgeuse/prep.py
[ -f work/geminids/plate_lake.npz ] || python3 scenes/geminids/land.py lake 1188 2112 2
python3 scenes/night_dark/render.py 3
