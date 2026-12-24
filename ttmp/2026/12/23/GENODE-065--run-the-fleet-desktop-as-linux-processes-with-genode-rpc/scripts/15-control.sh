#!/bin/bash
# Run the desktop on the original Linux layer plus the single fix that lets Blink start.
# usage: 15-control.sh APPLICATION... (run from the checkout, needs PREPARED like 01-build.sh)
set -euo pipefail
here=$(dirname "$(realpath "$0")") l=$(realpath "$(dirname "$0")/../sources/local")
base=$l/base-upgrade-only
rm -rf "$base" "$l/state-control"; mkdir -p "$base"
git archive f74d0f7 repos/base-linux | tar -x -C "$base" --strip-components=2
patch -s -d "$base" -p3 <"$here/probe/local-parent-upgrade.patch"
BASE_LINUX=$base "$here/01-build.sh" "$l/build-control" core lib/ld init timer/linux driver/framebuffer/sdl \
    driver/rtc/spec/linux server/lx_fs server/lx_terminal server/nitpicker server/event_filter \
    server/report_rom server/clipboard server/black_hole app/pointer >"$l/build-control.log" 2>&1
BUILD=$l/build-control STATE=$l/state-control "$here/07-desktop.sh" control 9 "$here/12-limit.sh" "$@"
