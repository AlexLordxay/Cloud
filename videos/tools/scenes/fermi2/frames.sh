#!/bin/bash
# «Парадокс Фермі», ч. 2: the step pictures (icons_cache.py, skips the ones already drawn), then all frames (render.py)
set -e
cd "$(dirname "$0")/../.."
[ -n "${SKIP_FRAMES:-}" ] && exit 0      # frames already drawn (e.g. a part re-rendered by hand)
python3 scenes/fermi2/icons_cache.py 4
python3 scenes/fermi2/render.py 4
