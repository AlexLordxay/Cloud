#!/bin/bash
# Усі 3D-кадри відео (~2,5 год на 4 ядрах; готові кадри пропускаються). Перед тим: карти Землі — scenes/year2026/frames.sh (без render.py),
# карти Місяця — work/moon (адреси в moonprep.py), модель «Вояджера» — work/events2026/voyager.glb, pip: bpy numba OpenEXR tifffile imagecodecs shapely
cd "$(dirname "$0")/../../.."; D=scenes/events2026/d3
[ -f work/events2026/church.png ] || python3 $D/church.py
c() { python3 $D/comp.py $1 $2 $3 || echo "FAIL $1"; }
b() { for try in 1 2; do python3 $D/bl.py $1 $2 $3 1 $4 ${5:-75} 2>&1 | grep -iE 'rror:|Traceback' ; done; c $1 $2 $3; }
c moonrise 61.2 65.35; c planets 37.8 44.05; c sea 45.2 50.4
b lunar 20.85 25.0 10; b voy 52.4 59.05 12
c aurB 8.9 14.45; c aurA 0 6.35
b ring 13.25 18.3 8 66; b orion 30.85 36.15 11 72
echo ALL3D
