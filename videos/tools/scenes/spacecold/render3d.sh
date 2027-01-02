#!/bin/bash
# усі 3D-кадри по черзі (готові пропускаються), потім Земля: bash scenes/spacecold/render3d.sh
cd "$(dirname "$0")/../.."; unset TEST; X="python3 scenes/spacecold/kosmo3d.py"; P="python3 scenes/spacecold/predmety.py"; K=work/spacecold
$X gachok 14 70 0 3.6 3; $X gachok 14 70 3.6 10.4 2; $X shlem 14 70 10.0 12.8 3; $P ruka 6 60 23.7 35.9 3; $P termos 18 66 18.6 24.2 3
$X noch 14 66 35.2 41.3 3; $X podykh 14 66 40.8 47.5 4; $X vody 14 66 59.7 67.6 4
python3 scenes/spacecold/pult.py scenes/spacecold/leblanc_1966.png $K/exr/pult 18 70 .9 50.0 55.4 2; $P kraplia 26 60 54.9 58.3 2
python3 scenes/spacecold/karpaty.py render 40 115; python3 scenes/spacecold/karpaty.py render 64 115 night; echo R3D_OK
