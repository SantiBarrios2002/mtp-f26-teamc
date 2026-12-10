#!/usr/bin/env python3
"""Runs ON A PI. Set the data rate for PANEL-started QM/SRI/MRM runs (GO button), in ~/mtp_transciever/config.json.

    python3 ~/test_files/setrate.py          # show the box's config.json
    python3 ~/test_files/setrate.py 1m       # 250k | 1m | 2m  -- do it on BOTH boxes, they must match
    python3 ~/test_files/setrate.py --clear  # back to the mode's own rate (configs/<mode>.json, 250k)

Only the "data_rate" key is touched; the box's other keys (role, ...) stay. NM ignores it (NMP-1 = 1 Mbps).
run_test.sh does not need this: it passes the rate with --config test_files/rates/<rate>.json.
Clear it after the battery so the panel is back to the competition settings.
"""

import json
import sys
from pathlib import Path

CONFIG = Path.home() / "mtp_transciever" / "config.json"
RATES = ("250k", "1m", "2m")

arg = sys.argv[1] if len(sys.argv) > 1 else None
box = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
if arg in RATES:
    box["data_rate"] = arg
elif arg == "--clear":
    box.pop("data_rate", None)
elif arg is not None:
    sys.exit(f"usage: setrate.py [{' | '.join(RATES)} | --clear]")
if arg is not None:
    CONFIG.write_text(json.dumps(box, indent=4) + "\n")
print(f"{CONFIG}: {json.dumps(box)}  -> data rate {box.get('data_rate', 'mode default (250k)')}")
