#!/bin/bash
# Гори для першої сцени й світанку (Blender): bash scenes/lastsunset/render3d.sh
cd "$(dirname "$0")/../.."; [ -f work/lastsunset/dem/z.npy ] || python3 scenes/lastsunset/demprep.py
python3 scenes/lastsunset/gory.py zoom 40 100 0 1 2 3 4 2>&1 | grep -E 'Error|Traceback|готово|ялин'; echo ZOOM_OK
