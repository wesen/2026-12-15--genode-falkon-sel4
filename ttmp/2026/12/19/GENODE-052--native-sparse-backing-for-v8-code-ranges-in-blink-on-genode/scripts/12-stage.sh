#!/bin/bash
# Rebuild the native component with its usual flags, check the exact release
# payload and stage it. Run after the diagnostic packer has exited.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=$(realpath "$here/../sources/local")
bin=depot/lab/bin/x86_64/blink_window/local/blink_window
build=$(dirname "$bin").build
touch repos/gems/experiments/blink/pool/pool.cc
make -j1 -C "$build" BLINK_ROOT="$PWD" \
    CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
actual=$(sha256sum "$build/bin/blink_window" |cut -d' ' -f1)
test "$actual" = "$(cut -d' ' -f1 "$out/release52.program")"
cp -L "$build/bin/blink_window" "$bin"
sha256sum --check "$out/release52.program"
