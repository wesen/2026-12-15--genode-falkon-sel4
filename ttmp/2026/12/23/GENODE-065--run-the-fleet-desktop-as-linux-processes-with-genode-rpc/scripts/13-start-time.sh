#!/bin/bash
# Measure the time from starting the tool to the first frame of the shell.
# usage: 13-start-time.sh [RUNS] (run from the checkout, BUILD= selects another build of the Linux layer)
set -u
l=$(realpath "$(dirname "$0")/../sources/local") display=:$((180 + RANDOM % 50))
for ((n = 1; n <= ${1:-3}; n++)); do
    rm -rf "$l/state-time" "$l/run-time"
    begin=$(date +%s%N)
    tool/fleet-linux start --build "${BUILD:-$l/build}" --depot "$l/desktop/depot" --state "$l/state-time" \
        --run "$l/run-time" --headless $display >"$l/time.out" 2>&1 &
    tool=$!
    for ((i = 0; i < 300; i++)); do
        grep -q "DESK frame=1 " "$l/run-time/log" 2>/dev/null && break
        sleep 0.05
    done
    echo "run $n: first frame of the shell after $((($(date +%s%N) - begin) / 1000000)) ms"
    for p in $(pgrep -x core); do
        [[ $(readlink "/proc/$p/cwd") == "$l/run-time" ]] && grep "open files" "/proc/$p/limits"
    done
    kill $tool; wait $tool 2>/dev/null
done
head -1 "$l/time.out"
