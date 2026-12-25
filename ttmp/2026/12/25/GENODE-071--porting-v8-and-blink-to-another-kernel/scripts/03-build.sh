#!/bin/bash
# Link the minimal programs on the build machine and fetch them.
#
# usage: 03-build.sh HOST CHECKOUT OUT
# HOST has ~/genode-066 from GENODE-066/scripts/04-send.sh and 05-build.sh: the
# compiler, the sources and all object files of the Linux build. This script
# mounts it read-only. Its own files go to ~/genode-071 on HOST.
# CHECKOUT is the path that the checkout has on this machine, and therefore also
# in the container.
set -euo pipefail
host=${1:?host} checkout=$(realpath "${2:?checkout}") out=${3:?output directory}
here=$(dirname "$(realpath "$0")")
mkdir -p "$out"
ssh "$host" 'mkdir -p genode-071/blink'
rsync -a "$here"/0[12]-*.cc "$here/09-static-dlsym.c" "$here/link.sh" "$host:genode-071/"
rsync -a "$checkout/repos/gems/experiments/blink/renderer" "$host:genode-071/blink/"
ssh "$host" "bwrap --ro-bind genode-066/root / --dev /dev --proc /proc --tmpfs /tmp --bind genode-071 /tmp/work \
    --unshare-all --die-with-parent --clearenv --setenv PATH /usr/bin --chdir '$checkout/build/blink/linux' \
    bash /tmp/work/link.sh"
rsync -z "$host":genode-071/{v8-minimal,v8-static,blink-minimal,blink-static} "$host:genode-071/*.txt" "$out/"
ls -la "$out"
