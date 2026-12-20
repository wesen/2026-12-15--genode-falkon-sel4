#!/bin/bash
# Build the window manager with the live views of Atlas. Run from the checkout.
# usage: 13-wm.sh PREPARED-CHECKOUT DIRECTORY
set -euo pipefail
from=$(realpath "$1") dir=$(realpath -m "$2")
b=$PWD/build/atlas-wm
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:/usr/local/bin:/usr/bin:/bin"
[[ -e $b/Makefile ]] || ./tool/create_builddir x86_64 BUILD_DIR="$b"
sed "s#$from#$PWD#g; s/MAKE += -j4/MAKE += -j6/" "$from/build/hw/etc/build.conf" >"$b/etc/build.conf"
nice make -C "$b" server/wm KERNEL=hw BOARD=pc \
    CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
mkdir -p "$dir"
cp -L "$b/bin/wm" "$dir/wm"
sha256sum "$dir/wm"
