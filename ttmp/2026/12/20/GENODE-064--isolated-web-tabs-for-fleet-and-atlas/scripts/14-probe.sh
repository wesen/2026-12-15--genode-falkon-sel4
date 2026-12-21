#!/bin/bash
# Probe exact generated C++ flags without modifying live Ninja outputs.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
probe=$here/../sources/local/probe
mkdir -p "$probe"
cd build/split-browser/gn/out
if [[ ! -s "$probe/commands" ]]; then
    ninja -t commands -s obj/genode_browser/{window/window,browser/browser,entry/entry}.o >"$probe/commands"
fi
python3 - "$probe" <<'PY'
from pathlib import Path
import shlex,subprocess,sys
probe=Path(sys.argv[1])
failed=[]
for line in (probe/'commands').read_text().splitlines():
    cmd=shlex.split(line)
    target=Path(cmd[cmd.index('-o')+1])
    for flag in ['-o','-MF']:
        pos=cmd.index(flag)+1
        cmd[pos]=str(probe/Path(cmd[pos]).name)
    print('Trial compile',target,flush=True)
    if subprocess.call(cmd):failed.append(target)
if failed:sys.exit(str(failed))
PY
