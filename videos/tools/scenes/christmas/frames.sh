#!/bin/bash
# «Перша зоря Святвечора»: all frames (frames.py over the plates of land.py; render the plates first:
#   python3 scenes/christmas/land.py <village|window|moonrise|carol> 1080 1920 1).
# Frames already made are kept — delete work/christmas/frames (or REDO=1) after changing comp.py / frames.py.
set -e
cd "$(dirname "$0")/../.."
python3 scenes/christmas/frames.py 4
