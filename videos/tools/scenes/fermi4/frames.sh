#!/bin/bash
# «Парадокс Фермі», ч. 4: all frames (render.py)
set -e
cd "$(dirname "$0")/../.."
[ -n "${SKIP_FRAMES:-}" ] && exit 0      # frames already drawn (e.g. a part re-rendered by hand)
python3 scenes/fermi4/render.py 4
