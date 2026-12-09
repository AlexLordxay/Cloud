#!/bin/bash
# «Твій місяць народження», ч. 2: all frames (the shared render.py in birth_month1, part 2; 4 workers; frames
# already made are kept — delete work/birth_month2/frames after changing render.py)
set -e
cd "$(dirname "$0")/../.."
python3 scenes/birth_month1/render.py 2 4
