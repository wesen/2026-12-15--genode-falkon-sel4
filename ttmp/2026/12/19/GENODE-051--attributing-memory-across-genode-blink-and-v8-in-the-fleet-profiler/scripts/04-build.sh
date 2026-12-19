#!/bin/bash
# Run from the prepared Genode root, with no concurrent builds in this tree.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
day=$(realpath "$here"/../../../18)
rebuild=$(realpath "$here"/../../GENODE-042--*/scripts/04-frame.sh)
out="$here/../sources/local"
mkdir -p "$out"
work=$(mktemp -d "$out/build.XXXXXX")
pack=$(realpath "$day"/GENODE-030--*/sources/local/pack)
image=fleet51
test ! -e "$pack/$image.img"
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:/home/manuel/.local/bin:/usr/local/bin:/usr/bin:/bin"
bl=repos/gems/experiments/blink
doc=build/blink/tree/third_party/blink/genode/document.cc
bin=depot/lab/bin/x86_64/blink_window/local/blink_window
cmp "$doc" "$bl/renderer/document.cc"
git diff --exit-code HEAD -- "$bl/src/app/blink_window" "$bl/renderer/document.cc"
cp -p "$bin" "$work/original"
git apply --check "$here/03-probe.patch"
git apply "$here/03-probe.patch"
restore() {
    git apply -R "$here/03-probe.patch"
    if [[ ! "$doc" -ef "$bl/renderer/document.cc" ]]; then cp "$bl/renderer/document.cc" "$doc"; fi
    cp -p "$work/original" "$bin"
    bash "$rebuild" >"$work/restore.log" 2>&1 || {
        cp -p "$work/original" "$bin"
        echo "Inspect $work/restore.log before the next build"
        return 1
    }
    cmp "$work/original" "$bin" || cp -p "$work/original" "$bin"
    echo "Restored original executable and sources"
}
trap restore EXIT
if [[ ! "$doc" -ef "$bl/renderer/document.cc" ]]; then cp "$bl/renderer/document.cc" "$doc"; fi
bash "$rebuild"
grep -m1 __wrap_mmap build/blink/window.map
bash "$day"/GENODE-019--*/scripts/05-pack.sh fleet "$image"
cp -p "$pack/$image.img.sha256" "$out/inputs.sha256"
mv "$pack/$image.img" "$out/probe.img"
sha256sum "$out/probe.img" > "$out/probe.sha256"
