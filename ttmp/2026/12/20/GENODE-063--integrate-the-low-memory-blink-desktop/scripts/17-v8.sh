#!/bin/bash
# Standalone V8. Reuse the desktop's compiler checks and host dispatch rules.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
python3 repos/gems/experiments/native_html/build-v8.py --configure-only
if [[ ! -s build/remote/linux.path ]];then
    bash "$s/03-host.sh" stage
    bash "$s/03-host.sh" check
fi
bash "$s/01-distributed.sh" "$1" 28 native
