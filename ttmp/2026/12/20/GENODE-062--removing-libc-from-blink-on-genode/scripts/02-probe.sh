#!/bin/bash
# Run in the prepared Genode source root. All new files are ticket-local.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
root=$(pwd)
cross="$root/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
test -x "${cross}g++"
test -d depot/cproc/api/base/2026-10-22
local_dir="$here/../sources/local"
mkdir -p "$local_dir"
dep=$(mktemp -d "$local_dir/probe.XXXXXXXX")
trap 'rm -rf -- "$dep"' EXIT
mkdir -p "$dep/lab/src/native62"
ln -s "$root/depot/cproc/api" "$dep/lab/api"
ln -s "$here/probe" "$dep/lab/src/native62/local"
git rev-parse HEAD
"${cross}g++" --version | head -1
make -s -j1 -f tool/depot/mk/build_bin_archive native62/local \
    USER=lab SPEC=x86_64 DEPOT_DIR="$dep" CROSS_DEV_PREFIX="$cross" >&2
binary="$dep/lab/bin/x86_64/native62/local/native62"
test -s "$binary"
readelf -Wd "$binary" | grep NEEDED
test "$(readelf -Wd "$binary" | awk '/NEEDED/ {print $5}')" = '[ld.lib.so]'
readelf -Wl "$binary" | awk '$1=="LOAD" { print }'
echo "Undefined dynamic names"
nm -D --undefined-only "$binary" | c++filt
sha256sum < "$binary"
if [[ ${1-} == --retain ]]; then
    install -m 644 "$binary" "$local_dir/native62"
fi
