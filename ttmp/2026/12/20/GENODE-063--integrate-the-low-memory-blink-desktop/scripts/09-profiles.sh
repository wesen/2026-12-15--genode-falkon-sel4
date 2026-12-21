#!/bin/bash
# From the fork, configure a fresh, disposable root outside the active Ninja graph.
set -euo pipefail
root=$PWD
exp=repos/gems/experiments
x=$exp/blink
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
scratch=$(mktemp -d "$PWD/build/profiles-XXXXXXXX")
echo "$scratch"
git archive HEAD "$x" "$exp/native_html" "$exp/web_browser" | tar -x -C "$scratch"
cd "$scratch"
mkdir -p depot build/{blink,native-v8}
ln -s "$root/depot/cproc" depot/cproc
ln -s "$root/build/utils" build/utils
cp -a "$root/build/native-v8/gn" build/native-v8/
cp -a "$root/build/blink/webui" build/blink/
cp -a "$root/build/headless-lab" build/
conf(){
    python3 "$x/configure.py" "$@" >config.log 2>&1 || { tail -28 config.log; return 1; }
    tail -1 config.log
    cat build/blink/out/window.profile
    test -s build/blink/out/obj/third_party/blink/genode/document.ninja
}
pa=base/allocator/partition_allocator/src/partition_alloc/page_allocator_internals_posix.h
gin=gin/isolate_holder.cc
conf --desktop
(cd build/blink/tree;sha256sum "$pa" "$gin") >desktop.sha256
grep -q set_initial_young_generation_size_in_bytes build/blink/tree/"$gin"
conf
cmp build/native-v8/chromium/"$gin" build/blink/tree/"$gin"
if cmp -s "$root/build/blink/tree/$pa" "build/blink/tree/$pa";then exit 1;fi
conf --browser
conf --desktop
(cd build/blink/tree; sha256sum -c ../../../desktop.sha256)
(cd "$root/build/blink/tree"; sha256sum -c "$scratch/desktop.sha256")
