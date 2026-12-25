#!/bin/bash
# Compile Blink and V8 on the build machine, in a copy of its own.
#
# usage: 07-build-on-host.sh HOST NAME CHECKOUT [NINJA-ARGUMENTS…]
# example: 07-build-on-host.sh uu.local f12-blink ~/code/others/sculpt-lab/g66
#
# HOST has ~/genode-066: a root directory with the compiler, the sources and all
# objects of the Linux build (5.9 GB). The first call copies it to ~/NAME, which
# takes half a minute. Later calls compile only what has changed. The original
# stays as it is.
#
# Before each build the directories below, which are ours, are sent from
# CHECKOUT, so that a change is made here and compiled there. Chromium's own
# files are changed with patches: blink/patches, then blink/configure.py.
set -euo pipefail
host=${1:?host} name=${2:?name} checkout=$(realpath "${3:?checkout}"); shift 3
[[ $name =~ ^[a-z0-9-]+$ && $name != genode-066 ]] || { echo "choose another name" >&2; exit 2; }
[[ $# -gt 0 ]] || set -- third_party/blink/genode:document
ssh "$host" "set -e; mkdir -p $name
    if [ ! -e $name/complete ]; then rm -rf $name/root; cp -a --reflink=auto genode-066/root $name/root; touch $name/complete; fi"
rsync -a --checksum "$checkout/repos/gems/experiments/blink/renderer" "$host:$name/root$checkout/repos/gems/experiments/blink/"
ssh "$host" "exec nice bwrap --bind $name/root / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --die-with-parent \
    --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --setenv PYTHONPATH '$checkout/build/python' \
    --setenv PYTHONDONTWRITEBYTECODE 1 --chdir '$checkout/build/blink/linux' ninja -j32 ${*@Q}"
