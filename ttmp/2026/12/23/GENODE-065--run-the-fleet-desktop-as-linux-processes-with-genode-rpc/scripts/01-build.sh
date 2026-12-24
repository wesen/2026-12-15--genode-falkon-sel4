#!/bin/bash
# Build the Linux version of Genode's lowest layer. Run from a prepared checkout.
# usage: 01-build.sh BUILD-DIRECTORY TARGET...
#   TARGETS of the first probe: core lib/ld init timer/linux driver/framebuffer/sdl test/rpc_time
# BASE_LINUX=DIRECTORY builds another copy of repos/base-linux.
# PREPARED=CHECKOUT supplies the toolchain and build.conf, for a worktree without them.
set -euo pipefail
here=$(dirname "$(realpath "$0")") b=$(realpath -m "$1")
shift
prepared=${PREPARED:-$PWD}
export PATH="$prepared/build/venv/bin:$prepared/build/utils/usr/bin:/usr/local/bin:/usr/bin:/bin"
[[ -e $b/Makefile ]] || ./tool/create_builddir x86_64 BUILD_DIR="$b" >/dev/null
# The timer probe is a repository of its own, so the checkout stays clean.
mkdir -p "$b/probe/src/test"
rm -rf "$b/probe/src/test/rpc_time"
cp -r "$here/probe/rpc_time" "$b/probe/src/test/"
sed -e "s#$prepared#$PWD#g" -e 's/MAKE += -j4/MAKE += -j6/' \
    -e "s#^REPOSITORIES += .*repos/base-\$(KERNEL)#REPOSITORIES += ${BASE_LINUX:-$PWD/repos/base-linux}#" \
    -e "0,/^REPOSITORIES += .*repos\/base\$/s##REPOSITORIES += $b/probe\n&#" \
    "$prepared/build/hw/etc/build.conf" >"$b/etc/build.conf"
nice make -C "$b" "$@" KERNEL=linux BOARD=linux \
    CROSS_DEV_PREFIX="$prepared/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
