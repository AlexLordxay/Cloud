#!/bin/bash
# «Оновлення 1.1»: the site's screen recording on a phone (rec_ui.js) and full-frame for the 3D moments (FULL=1),
# put together over the Milky Way (frames.py). SITE = the site folder to record (main, without the sandbox).
set -e
cd "$(dirname "$0")"
[ -n "${SKIP_FRAMES:-}" ] && exit 0
if [ ! -d ../../work/update11/screen/JF ]; then
  node rec_ui.js "${SITE:-../../../../planetarium}" A,B,E,F,G,H
  FULL=1 node rec_ui.js "${SITE:-../../../../planetarium}" GF,IF,JF
fi
python3 frames.py 4
