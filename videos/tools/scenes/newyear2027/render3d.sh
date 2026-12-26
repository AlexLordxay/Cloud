#!/bin/bash
# Усі Blender-кадри (~1,5 год на 4 ядрах; готові кадри руху пропускаються). З videos/tools: bash scenes/newyear2027/render3d.sh
cd "$(dirname "$0")/../.."; D=scenes/newyear2027; S=work/newyear2027/still
for s in moon saturn forest church panoA panoB; do [ -f $S/$s.done ] || { python3 $D/stills.py $s 40 100 2>&1 | grep -iE 'rror:|Traceback|Saved' && touch $S/$s.done; }; done
for try in 1 2 3; do (python3 $D/village.py 0 4.2 10 72 2>&1 | grep -iE "rror:|Traceback") & python3 $D/village.py 4.2 7.6 10 72 2>&1 | grep -iE "rror:|Traceback"; wait; done
echo ALL3D
