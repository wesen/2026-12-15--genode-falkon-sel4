#!/bin/bash
# Start the desktop on an invisible screen, take a screenshot and list its processes.
# usage: 07-desktop.sh NAME SECONDS [COMMAND...] (run from the checkout)
# COMMAND runs after SECONDS, with DISPLAY set. Results go to sources/local/NAME.*
set -euo pipefail
here=$(dirname "$(realpath "$0")") l=$(realpath "$(dirname "$0")/../sources/local")
name=$1 seconds=$2 display=:$((80 + RANDOM % 100)); shift 2
tool/fleet-linux start --build "${BUILD:-$l/build}" --depot "${DEPOT:-$l/desktop/depot}" --state "${STATE:-$l/state}" \
    --run "$l/run-$name" --headless $display >"$l/$name.out" 2>&1 &
tool=$!
trap 'kill $tool 2>/dev/null; wait $tool 2>/dev/null || true' EXIT
sleep "$seconds"
export DISPLAY=$display RUN=$l/run-$name OUT=$l/$name
[[ $# == 0 ]] || "$@" || echo "command failed: $*"
import -window root "$l/$name.png"
"$here/04-processes.sh" >"$l/$name.processes"
cp "$l/run-$name/log" "$l/$name.log"
