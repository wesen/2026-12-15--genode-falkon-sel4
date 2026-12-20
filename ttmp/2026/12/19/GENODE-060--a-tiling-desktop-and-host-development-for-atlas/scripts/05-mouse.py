#!/usr/bin/env python3
"""Use the mouse in a guest. Run in the Genode checkout.
05-mouse.py RUN ACTION ...   X,Y clicks, right:X,Y and double:X,Y do what they say,
wheel:X,Y,STEPS scrolls down for a positive number, drag:X,Y,DX,DY, move:X,Y"""
# QEMU documents 4 as the right button, but that is the middle one.
import runpy, sys
from pathlib import Path
here = Path(__file__).resolve().parent
replay = runpy.run_path(str(next((here/"../../../18").resolve().glob("GENODE-019--*/scripts/09-replay.py"))))
replay["do"].__globals__.update(guest=sys.argv[1], logs=here.parent/"sources/local")
do = replay["do"]
for action in sys.argv[2:]:
    kind, _, rest = action.rpartition(":")
    x, y, *more = map(int, rest.split(","))
    replay["at"](x, y)
    if kind == "":
        replay["click"]()
    elif kind == "right":
        do("mouse_button 2", "wait:0.1", "mouse_button 0", "wait:0.35")
    elif kind == "double":
        do("mouse_button 1", "wait:0.05", "mouse_button 0", "wait:0.08", "mouse_button 1", "wait:0.05", "mouse_button 0", "wait:0.35")
    elif kind == "wheel":
        step = -1 if more[0] > 0 else 1
        do(*[f"mouse_move 0 0 {step}", "wait:0.06"]*abs(more[0]), "wait:0.3")
    elif kind == "drag":
        do("mouse_button 1", "wait:0.15")
        for _ in range(10):
            do(f"mouse_move {more[0]//10} {more[1]//10}", "wait:0.05")
        do("mouse_button 0", "wait:0.5")
    elif kind != "move":
        sys.exit(f"unknown action {action}")
