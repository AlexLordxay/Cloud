#!/bin/bash
# «Парадокс Фермі», ч. 3: all frames (render.py)
set -e
cd "$(dirname "$0")/../.."
[ -n "${SKIP_FRAMES:-}" ] && exit 0      # frames already drawn (e.g. a part re-rendered by hand)
python3 scenes/fermi3/render.py 4
