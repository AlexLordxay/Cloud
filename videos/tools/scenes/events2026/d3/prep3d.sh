#!/bin/bash
# Нове середовище: пакети, карти Землі й неба, карти Місяця, моделі — усе, що треба для 3D-сцен (d3/). ~10–15 хв, ~2,5 ГБ у work/
set -e; cd "$(dirname "$0")/../../.."
pip install -q bpy numba opencv-python-headless pillow imageio-ffmpeg scipy scikit-image OpenEXR tifffile imagecodecs shapely astronomy-engine 2>&1 | grep -v -i warn || true
sed '/render.py/d' scenes/year2026/frames.sh > scenes/year2026/_maps.sh; bash scenes/year2026/_maps.sh; rm scenes/year2026/_maps.sh      # Земля, хмари, небо -> work/year2026
mkdir -p work/moon work/events2026; cp scenes/events2026/d3/assets/church.png scenes/events2026/d3/assets/voyager.glb work/events2026/; cp scenes/events2026/labels.json work/events2026/
B=https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720      # NASA SVS CGI Moon Kit
[ -f work/moon/ldem16.tif ] || curl -sfL -o work/moon/ldem16.tif $B/ldem_16_uint.tif
[ -f work/moon/ldem64.tif ] || curl -sfL -o work/moon/ldem64.tif $B/ldem_64_uint.tif
[ -f work/moon/color16k.tif ] || curl -sfL -o work/moon/color16k.tif $B/lroc_color_16bit_srgb_16k.tif
python3 scenes/events2026/d3/moonprep.py; echo "3D готове: python3 scenes/events2026/d3/comp.py moonrise 63 63 /tmp/t.jpg — перевірка"
