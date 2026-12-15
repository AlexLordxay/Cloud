#!/bin/bash
# «Оновлення 1.1»: the phone with the site's screen recording (rec_ui.js, needs the site folder) over the Milky Way
set -e
cd "$(dirname "$0")"
[ -n "${SKIP_FRAMES:-}" ] && exit 0
[ -d ../../work/update11/screen/J ] || node rec_ui.js "${SITE:-../../../../planetarium}"
python3 frames.py 4
