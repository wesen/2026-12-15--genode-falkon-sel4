#!/usr/bin/env python3
"""Point and click in a guest. Run in the Genode checkout: 05-mouse.py RUN X,Y [X,Y ...]"""
import runpy, sys
from pathlib import Path
here = Path(__file__).resolve().parent
replay = runpy.run_path(str(next((here/"../../../18").resolve().glob("GENODE-019--*/scripts/09-replay.py"))))
replay["do"].__globals__.update(guest=sys.argv[1], logs=here.parent/"sources/local")
for point in sys.argv[2:]:
    replay["at"](*map(int, point.split(",")))
    replay["click"]()
