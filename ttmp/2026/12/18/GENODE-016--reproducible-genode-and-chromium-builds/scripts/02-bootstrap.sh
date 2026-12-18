#!/bin/bash
# From sculpt-lab/source. Only input archives and host tools may be reused.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
local=$here/../sources/local
work=$local/work
pin=d5a346015442c0ef6f351ff1077543fd8022639b
public=../genode-26.10/public
mkdir -p "$local"
sha256sum --check "$here/inputs.sha256"
mkdir "$work"
git archive "$pin" | tar -x -C "$work"
printf '%s\n' "$pin" > "$local/revision"
mkdir -p "$work/build/headless-lab/downloads" "$work/build/utils" "$work/build/venv"
cp build/headless-lab/downloads/{invalidation,libphonenumber,omnibox-common,policy-resources,sync,third_party-libphonenumber,translate}.tar.gz "$work/build/headless-lab/downloads/"
for path in cproc/api/{libc/2026-10-27,stdcxx/2026-09-28,nss3/2025-05-26,expat/2026-10-13,mesa-minimal/2026-10-13} cproc/src/qt6_webengine/2026-10-27-a; do
    dest=$work/depot/${path%/*}
    mkdir -p "$dest"
    tar -xJf "$public/$path.tar.xz" -C "$dest"
done
test ! -e "$work/depot/cproc/bin"
echo "Unpacked the pinned source and target headers"
bash "$here/03-isolate.sh" python3 -B repos/gems/experiments/native_html/build-v8.py --prepare-only
