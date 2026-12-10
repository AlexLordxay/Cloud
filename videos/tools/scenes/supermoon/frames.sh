#!/bin/bash
# «Суперповня»: all frames (render.py; NASA CGI Moon Kit maps in work/supermoon/nasa — see moon.py)
set -e
cd "$(dirname "$0")/../.."
python3 scenes/supermoon/render.py 4
