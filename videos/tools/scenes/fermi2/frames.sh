#!/bin/bash
# «Парадокс Фермі», ч. 2 (переробка 14.12): all frames (render.py draws the 3D step pictures itself, icons3d.py)
set -e
cd "$(dirname "$0")/../.."
[ -n "${SKIP_FRAMES:-}" ] && exit 0      # frames already drawn (e.g. a part re-rendered by hand)
python3 scenes/fermi2/render.py 3      # 4 workers ran out of memory (15 GB) on the 3D micro shots
