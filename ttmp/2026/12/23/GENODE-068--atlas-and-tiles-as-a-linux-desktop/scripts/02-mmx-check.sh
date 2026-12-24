#!/bin/bash
# Which object files that a compiler wrote (not an assembler) use the MMX registers?
# Such code has to end with emms, or x87 instructions fail later on the same thread.
# As a control, one file of Skia is compiled a second time without -mno-mmx.
# usage: 02-mmx-check.sh HOST    (run from the checkout, the object files are on HOST)
set -euo pipefail
ssh "$1" bash -s -- "$PWD/build/blink/linux" <<'END2'
set -euo pipefail
root=$HOME/genode-066/root; cd "$root$1"; mkdir -p obj/mmx-control
inside() { bwrap --bind "$root" / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --die-with-parent --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --chdir "$1" "${@:2}"; }
file=obj/skia/skia/SkBlitMask_opts_sse42.o
[[ -e $file ]] || file=$(grep -rlE 'blit_mask_d32_a8_black' obj/skia --include='*.o' | head -1)
command=$(inside "$1" ninja -t commands "$file" | tail -1)
[[ $command = *-mno-mmx* ]]
command=${command//-mno-mmx/}
inside "$1" sh -c "${command//$file/obj/mmx-control/old.o}"
one() {
    for o; do
        # Most compilations leave no signature because of -fno-ident. NASM always signs.
        readelf -p .comment "$o" 2>/dev/null | grep -qE 'NASM|Netwide' && continue
        objdump -d --no-show-raw-insn "$o" | awk -v o="$o" '
            /^[0-9a-f]+ </ {f = $2; next} /%mm[0-7]/ {m[f]++} / emms/ {e[f]++}
            END {for (f in m) print o, f, "MMX", m[f], "emms", e[f] + 0}'
    done
}
export -f one
find obj -name '*.o' -print0 | xargs -0 -P 30 -n 40 bash -c 'one "$@"' - | c++filt | sort > /tmp/g66-mmx || true
echo "$(find obj -name '*.o' | wc -l) object files"
for part in mmx-control 'third_party/(ffmpeg|libvpx)' .; do
    echo "== $part: $(grep -cE "^obj/$part" /tmp/g66-mmx || true) functions with MMX registers"
    [[ $part = third* ]] || grep -E "^obj/$part" /tmp/g66-mmx | grep -vE '^obj/third_party/(ffmpeg|libvpx)' | cut -c1-170 | head -20 || true
done
rm -r /tmp/g66-mmx obj/mmx-control
END2
