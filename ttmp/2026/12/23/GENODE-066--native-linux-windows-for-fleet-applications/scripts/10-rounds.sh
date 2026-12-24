#!/bin/bash
# Repeat the build while a round still completes steps that an earlier one could not.
# usage: 10-rounds.sh HOST JOBS LOG
here=$(dirname "$(realpath "$0")")
for ((round = 1; round <= 4; round++)); do
    while pgrep -f "^ssh .*ServerAliveInterval=30 $1 bash -s" >/dev/null; do sleep 2; done
    "$here/05-build.sh" "$1" "$2" >"$3" 2>&1 && break
    cp "$3" "$3.$round"
    grep -q "^FAILED" "$3" || break
    before=${failed:-}; failed=$(grep "^FAILED" "$3" | sort | md5sum)
    [[ $failed != "$before" ]] || break
done
echo "finished after round $round" >>"$3"
