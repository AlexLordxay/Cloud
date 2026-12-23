#!/bin/bash
# «Віфлеємська зоря»: the panorama (once), then all frames (render.py, 2 workers; frames already made are kept)
set -e
cd "$(dirname "$0")/../.."
[ -f work/bethlehem/pano.npz ] || python3 scenes/bethlehem/land.py
python3 scenes/bethlehem/render.py 2
