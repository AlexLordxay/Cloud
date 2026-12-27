#!/bin/bash
# Уся Blender-частина (~3–4 год на 4 ядрах, готові кадри пропускаються). З videos/tools: bash scenes/birthvideo/render3d.sh
cd "$(dirname "$0")/../.."; B="python3 scenes/birthvideo/b3d.py"; [ -f work/birthvideo/photo.png ] || python3 scenes/birthvideo/bust.py; [ -f work/birthvideo/env_earth.exr ] || python3 scenes/birthvideo/film.py env
f() { grep -iE 'rror:|Traceback|line [0-9]'; }
s() { read a b < <(python3 -c "import sys;sys.path.insert(0,'scenes/birthvideo');import rig;print(*rig.span('$1'))"); $B $1 $a $b 8 72 2>&1 | f; }
(for x in hook neptune jupiter mars earth; do s $x; done; echo A-OK) &
([ -f work/birthvideo/house_dark.exr ] || { $B still 56 100; $B dark 48 100; } 2>&1 | f; for x in house saturn moon; do s $x; done; echo B-OK) & wait
for x in hook neptune jupiter mars earth house saturn moon; do s $x; done; echo ALL3D
