#!/bin/bash
# Run repos/base-linux/run/managed_ds.run without Genode's run tool.
# usage: 05-memory-test.sh BUILD-DIRECTORY [RUN-DIRECTORY]
# BUILD needs core, lib/ld, init and test/managed_ds. CORE=DIRECTORY takes core and ld from another build.
set -euo pipefail
b=$(realpath "$1") run=$(realpath -m "${2:-$1/managed_ds}")
script=$PWD/repos/base-linux/run/managed_ds.run
rm -rf "$run"; mkdir -p "$run"
cp -L "${CORE:-$b}/bin/core-linux" "$run/core"
cp -L "${CORE:-$b}/bin/ld-linux.lib.so" "$run/ld.lib.so"
cp -L "$b/bin/init" "$b/bin/test-managed_ds" "$run/"
sed -n '/^install_config {/,/^}/p' "$script" | sed '1d;$d' >"$run/config"
# PAGES=N only measures the time for attaching N pages.
[[ -z ${PAGES:-} ]] || sed -i "/^+ start test-managed_ds/a\\  + config | pages: $PAGES" "$run/config"
cd "$run"
# A separate process group contains core and all components of this run, and nothing else.
setsid ./core >"$run.raw" 2>&1 &
group=$!
trap 'kill -KILL -- -$group 2>/dev/null || true' EXIT
for ((i = 0; i < ${SECONDS_MAX:-25} * 10; i++)); do
    grep -qE "${PAGES:+regions: OK|}test succeeded|uncaught exception|regions reached" "$run.raw" && { sleep 0.3; break; }
    sleep 0.1
done
sed 's/\x1b\[[0-9;]*m//g' "$run.raw" | tee "$run.log"
[[ -z ${PAGES:-} ]] || exit 0
grep -q 'managed dataspace test succeeded' "$run.log" &&
    [[ $(grep -c signum=11 "$run.log") == 3 ]] && ! grep -q tolerated "$run.log" && echo PASS || { echo FAIL; exit 1; }
