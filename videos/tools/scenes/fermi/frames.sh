#!/bin/bash
# «Парадокс Фермі», ч. 1: all frames (render.py)
set -e
cd "$(dirname "$0")/../.."
python3 scenes/fermi/render.py 4
