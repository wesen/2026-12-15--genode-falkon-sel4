#!/bin/bash
# If Chromium's generated headers are still pending, wait for Ninja to produce them.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
while true; do
    if bash "$s/14-probe.sh" >"$l/attempt.log" 2>&1;then cat "$l/attempt.log";exit 0;fi
    cat "$l/attempt.log"
    header=$(sed -n 's/.*fatal error: \([^: ]*\): No such file or directory.*/\1/p' "$l/attempt.log"|head -1)
    [[ -n "$header" && "$header" != /* && "$header" != *..* ]] || exit 1
    while [[ ! -s "build/split-browser/gn/out/gen/$header" ]];do
        tmux has-session -t =g64-again || exit 1
        sleep 20
    done
done
