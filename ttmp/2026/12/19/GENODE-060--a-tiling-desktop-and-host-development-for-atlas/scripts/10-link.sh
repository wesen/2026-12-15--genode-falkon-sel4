#!/bin/bash
# Link blink_window against the archive of 09-compile.sh, with the options of the
# desktop in GENODE-055. Run from the checkout.
# usage: 10-link.sh PREPARED-CHECKOUT DIRECTORY [memory]
# memory: the page pools of GENODE-056 and 059, 128 KiB units and tables on demand.
# The packs go with the program: each build numbers its resources anew.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
from=$(realpath "$1") dir=$(realpath -m "$2")
mkdir -p "$dir"
out=$dir/blink_window
lab=$PWD/depot/lab
build=$lab/bin/x86_64/blink_window/local.build
old=$from/depot/lab/bin/x86_64/blink_window/local.build
mkdir -p "$build/etc" "$lab/src/blink_window"
ln -sfn "$PWD/repos/gems/experiments/blink" "$lab/src/blink_window/local"
ln -sfn "$PWD/tool/builddir/build.mk" "$build/Makefile"
for f in build specs tools; do sed "s#$from#$PWD#g" "$old/etc/$f.conf" >"$build/etc/$f.conf"; done
# Exception tables need no relocation. In the text segment all windows share them.
python3 -B "$(realpath "$here"/../../GENODE-053--*/scripts/03-unwind.py)" "$PWD/build/blink/split.ld"
flags=-DFLEET_TRIM layout=$PWD/build/blink/split.ld
if [[ ${3:-} == memory ]]; then
    flags+=" -DFLEET_NATIVE -DFLEET_PAGED_TABLES -DFLEET_RECLAIM -DFLEET_FINE_PA"
    layout=$(realpath "$here"/../../GENODE-056--*/sources/local/tables.ld)
fi
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:/usr/local/bin:/usr/bin:/bin"
touch repos/gems/experiments/blink/src/app/blink_window/main.cc repos/gems/experiments/blink/pool/pool.cc
make -j2 -C "$build" BLINK_ROOT="$PWD" "CC_OPT_main=$flags" LD_SCRIPT_DYN="$layout" \
    CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
cp -L "$build/bin/blink_window" "$out"
[[ $(readelf -W --dyn-syms "$out") == *' malloc_conf'* ]]
gen=build/blink/out/gen/third_party/blink/public
cp -L $gen/resources/blink_resources.pak $gen/strings/blink_strings_en-US.pak build/blink/out/icudtl.dat "$dir/"
(cd "$dir"; sha256sum *)
