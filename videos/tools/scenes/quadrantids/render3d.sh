#!/bin/bash
# Усі Blender-кадри «Квадрантид» (~2 год на 4 ядрах, готові пропускаються). З videos/tools: bash scenes/quadrantids/render3d.sh
cd "$(dirname "$0")/../.."; D=scenes/quadrantids; K=work/quadrantids; [ -f $K/dem/z.npy ] || python3 $D/demprep.py
while pgrep -f "ridge.py anim" >/dev/null; do sleep 5; done
[ -f $K/still/d.exr ] || python3 $D/ridge.py still $K/still 40 100 2>&1 | grep -E 'Error:|Traceback'
for k in 1 2; do python3 $D/ridge.py anim 0 10.6 11 70 2>&1 | grep -E 'Error:|Traceback'; python3 $D/eh1.py anim 21.6 30.8 12 66 2>&1 | grep -E 'Error:|Traceback'; done; echo ALL3D
