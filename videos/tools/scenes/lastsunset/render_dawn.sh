#!/bin/bash
# світанок: чистовий краєвид, тоді прапор двома половинами по черзі (готові кадри пропускаються)
cd "$(dirname "$0")/../.."; while pgrep -f "gory.py zoom" >/dev/null; do sleep 4; done
python3 scenes/lastsunset/svitanok.py still 40 100 2>&1 | grep -E 'Error|Traceback|готово'
python3 scenes/lastsunset/svitanok.py flag 40.0 49.5 9 100 2>&1 | grep -E 'Error|Traceback'; echo DAWN_OK
