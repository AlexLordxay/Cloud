#!/bin/bash
# «Парадокс Фермі», ч. 5: the forest plates (once), then all frames (render.py)
set -e
cd "$(dirname "$0")/../.."
[ -n "${SKIP_FRAMES:-}" ] && exit 0      # frames already drawn (e.g. a part re-rendered by hand)
[ -f work/fermi5/plate_up.npz ] || python3 scenes/fermi5/plates.py
python3 scenes/fermi5/render.py 4
