#!/bin/bash
# «Твій місяць народження», ч. 1: all frames (render.py, 4 workers; frames already made are kept — delete
# work/birth_month1/frames after changing render.py)
set -e
cd "$(dirname "$0")/../.."
python3 scenes/birth_month1/render.py 1 4
