#!/bin/bash
# Уся Blender-частина (~3–4 год на 4 ядрах, готові кадри пропускаються). З videos/tools: bash scenes/birthvideo/render3d.sh
#   render3d.sh photo — лише поміняти фото: старі сцени переносить у work/birthvideo/old і рахує тільки лінзу (~30–40 хв)
cd "$(dirname "$0")/../.."; W=work/birthvideo; B="python3 scenes/birthvideo/b3d.py"; [ -f $W/photo.png ] || python3 scenes/birthvideo/bust.py; [ -f $W/env_earth.exr ] || python3 scenes/birthvideo/film.py env
f() { grep -E ' Error|Error:|Traceback' | grep -v CUEW; }
sp() { python3 -c "import sys;sys.path.insert(0,'scenes/birthvideo');import rig;print(*rig.span('$1'))"; }
s() { $B $1 $(sp $1) 8 72 2>&1 | f; }
if [ "$1" = photo ]; then
  mkdir -p $W/old; for x in hook neptune saturn jupiter mars moon earth; do [ -d $W/old/$x ] || mv $W/exr/$x $W/old/$x; rm -rf $W/exr/${x}_roi; $B $x $(sp $x) 8 72 roi 2>&1 | f; python3 scenes/birthvideo/swap.py $x $W/old/$x -any; done
  rm -rf $W/exr/horb; $B horb 47.2 51.6 8 72 2>&1 | f; echo PHOTO-OK; exit; fi
(for x in hook neptune jupiter mars earth; do s $x; done; echo A-OK) &
([ -f $W/house_dark.exr ] || { $B still 56 100; $B dark 48 100; } 2>&1 | f; for x in house saturn moon; do s $x; done; echo B-OK) & wait
for x in hook neptune jupiter mars earth house saturn moon; do s $x; done; echo ALL3D
# потім чиста лінза для Сатурна й Місяця: b3d.py <сцена> <t0 t1> 8 72 roi clean → swap.py (див. HANDOFF)
