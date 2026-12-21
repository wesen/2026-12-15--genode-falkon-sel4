#!/bin/bash
# From the integrated fork, after the four Ninja targets are complete.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
local=$(realpath "$here/../sources/local")
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
x=repos/gems/experiments
"$x/blink/link"
tool/stage-fleet
bash "$here/05-packages.sh"
tool/stage-fleet "$1"
bash "$here/05-packages.sh" documents
python3 -B "$here/08-edit.py"
tool/pack-sculpt-image fleet hw "$local/desktop.img"
