#!/bin/bash
# «Бетельгейзе»: the data and plates (once), then all frames (frames.py in two halves; resumable), merged labels.
set -e
cd "$(dirname "$0")"
W=../../work/betelgeuse; mkdir -p $W
[ -f $W/mw_eq.npy ] || python3 prep.py
for p in "hook 1242 2208" "now 1188 2112" "day 1188 2112" "shadows 1188 2112" "moon 1188 2112"; do
  set -- $p; [ -f $W/plate_$1.npz ] || python3 plate.py $1 $2 $3 2
done
if [ "$(ls $W/frames 2>/dev/null | wc -l)" -lt 1500 ]; then
  python3 frames.py 0 750 & python3 frames.py 750 1500; wait
fi
[ -f $W/labels.json ] || python3 -c "import json,glob; d={}; [d.update(json.load(open(f))) for f in sorted(glob.glob('$W/labels_*.json'))]; json.dump(d, open('$W/labels.json','w'))"
