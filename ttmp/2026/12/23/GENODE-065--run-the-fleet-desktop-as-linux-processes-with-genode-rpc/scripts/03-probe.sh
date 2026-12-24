#!/bin/bash
# First probes: four V8 workers, then one Blink window, as Linux processes.
# Run from a prepared checkout. usage: 03-probe.sh IMAGE DIRECTORY workers|blink [SECONDS]
# IMAGE is a Sculpt disk with the Fleet packages. The program files are used unchanged.
set -euo pipefail
here=$(dirname "$(realpath "$0")") image=$(realpath "$1") dir=$(realpath -m "$2") kind=$3 seconds=${4:-10}
x=$PWD/repos/gems/experiments depot=${DEPOT:-$PWD/depot} b=$dir/build run=$dir/$kind lab=/depot/lab
# BUILD=DIRECTORY uses another build of base-linux.
b=${BUILD:-$b}
[[ -x $b/bin/core-linux ]] || "$here/01-build.sh" "$b" core lib/ld init timer/linux driver/framebuffer/sdl test/rpc_time >"$dir.log" 2>&1
rm -rf "$run"; mkdir -p "$run"
for pair in core-linux:core ld-linux.lib.so:ld.lib.so linux_timer:timer init:init fb_sdl:fb_sdl rpc_time:rpc_time; do
    cp -L "$b/bin/${pair%%:*}" "$run/${pair#*:}"
done
c=/depot/cproc/bin/x86_64
"$here/02-files.sh" "$image" "$run" $c/libc/2026-10-27-a/{libc,libm}.lib.so $c/stdcxx/2026-10-27/stdcxx.lib.so \
    $c/expat/2026-10-27/expat.lib.so $c/vfs/2026-10-22/vfs.lib.so $c/vfs_pipe/2026-10-27/vfs_pipe.lib.so \
    $c/vfs_jitterentropy/2026-10-22/vfs_jitterentropy.lib.so $c/vfs_xoroshiro/2026-10-22/vfs_xoroshiro.lib.so \
    /depot/genodelabs/bin/x86_64/report_rom/2026-10-22/report_rom $lab/raw/js_service/local/icudtl.dat
cp "$here/probe/$kind.config" "$run/config"
if [[ $kind == workers ]]; then
    "$here/02-files.sh" "$image" "$run" $lab/bin/x86_64/js_service/local/js_service
    raw=$x/js_services/raw
    cat "$raw/protocol.js" "$raw/store.js" >"$run/store.js"
    cat "$raw/protocol.js" "$raw/console.js" >"$run/console.js"
    cp "$raw/notices.js" "$raw/probe.js" "$run/"
    for role in store console notices probe; do printf %s $role >"$run/$role.role"; done
    sed 's/^    + device  rtc     | + rtc$/    + device  rtc     | + null/' "$raw/service.config" >"$run/service.config"
    sed '/^+ vfs$/a\  + dir data | + ram' "$run/service.config" >"$run/store.config"
else
    raw=$lab/raw/blink_window/local
    "$here/02-files.sh" "$image" "$run" $lab/bin/x86_64/blink_window/local/blink_window \
        $raw/{blink_resources.pak,blink_strings_en-US.pak,fonts.conf,blink.config}
    sed -i 's/^    + device  rtc     | + rtc$/    + device  rtc     | + null/' "$run/blink.config"
    cp "$depot"/genodelabs/bin/x86_64/nitpicker/2026-10-22/nitpicker "$depot"/genodelabs/raw/ttf-bitstream-vera-minimal/2019-02-25/*.ttf "$run/"
    cp "$here/probe/index.html" "$run/"
    printf demo >"$run/role"
fi
chmod +x "$run"/*
cd "$run"
if [[ $kind == blink ]]; then
    Xvfb :77 -screen 0 1100x800x24 >/dev/null 2>&1 & screen=$!
    trap 'kill $screen' EXIT
    sleep 0.7
    (sleep $((seconds-2)); DISPLAY=:77 import -window root "$run.png") &
fi
# SDL turns the polite stop signal into an event, so stop the whole process group with KILL.
DISPLAY=:77 timeout -s KILL "$seconds" ./core 2>&1 | sed -u 's/\x1b\[[0-9;]*m//g' >"$run.log" || true
grep -E "PASS|RPC ns|alloc|first frame|rror" "$run.log" || { tail "$run.log"; exit 1; }
