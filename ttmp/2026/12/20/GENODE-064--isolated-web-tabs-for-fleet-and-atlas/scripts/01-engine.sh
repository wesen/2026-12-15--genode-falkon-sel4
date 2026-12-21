#!/bin/bash
# Reuse the tested compiler dispatch and object checks; change only GN output and targets.
set -euo pipefail
from=$(realpath "$1")
s=$(dirname "$(realpath "$0")")
prior=$(echo "$s"/../../GENODE-063--*/scripts)
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
out=build/split-browser/gn/out
mkdir -p build/remote
test -L build/split-browser/remote || ln -s ../remote build/split-browser/remote
cp "$from/build/remote/server" build/remote/
sed -e "s|^here=.*|here=$prior|" -e '/^if \[\[ .*native.*then/,/^fi$/d' \
    -e '/^bash build\/remote\/compile.sh/i sed -i -e "s|cd build/blink/out|cd build/split-browser/gn/out|" -e "/^targets=(/,/pak)/c targets=(obj/genode_browser/entry/entry.o genode_browser:browser headless_lib_data.pak headless_lib_strings.pak icudtl.dat)" build/remote/compile.sh' \
    "$prior/01-distributed.sh" >build/remote/distribute.sh
sed -e "s|^here=.*|here=$prior|" -e '/^bash build\/remote\/host.sh/i sed -i "s|work/blink/out|work/split-browser/gn/out|" build/remote/host.sh' \
    "$prior/03-host.sh" >build/remote/probe.sh
case ${2:-compile} in
  compile)
    bash build/remote/distribute.sh "$from" 28 probe
    if [[ ! -s build/remote/host-matched ]];then
      ninja -C "$out" -j5 host/obj/third_party/icu/bundled_icui18n/curramt.o
      test -s build/remote/linux.path || bash build/remote/probe.sh stage
      bash build/remote/probe.sh check
    fi
    bash build/remote/distribute.sh "$from" 28 ;;
  clean) bash build/remote/probe.sh clean ;;
esac
