#!/bin/bash
# Verify this Genode x86 binutils version matches the exact path exclusion
# in thin archives, including the case where a member has a long path.
# From source/ in the prepared checkout.
set -euo pipefail
work=$(dirname "$(pwd -P)")/b61-stage/build
prefix="$work/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
tmp=$(mktemp -d "$work/test-link61.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
mkdir -p chrome/v8
for sym in other ostreams;do
    printf '.section .data.rel.ro._ZTV%s,"aw"\n.globl vt_%s\nvt_%s: .quad __cxa_pure_virtual\n' \
        "$sym" "$sym" "$sym" | "${prefix}as" -o "$tmp/chrome/v8/$sym.o"
done
cat > entry.s <<'ASM'
.text
.globl __cxa_pure_virtual
.hidden __cxa_pure_virtual
__cxa_pure_virtual: ret
ASM
"${prefix}as" entry.s -o entry.o
ar crsT document.a "$tmp"/chrome/v8/*.o
cat > test.ld <<'LD'
SECTIONS {
 . = 0x10000;
 .text : { *(.text) }
 .fixed61 (READONLY) : { *(EXCLUDE_FILE (*ostreams.o) .data.rel.ro._ZTV*) }
 . = ALIGN(4096);
 .data.rel.ro : { *(.data.rel.ro*) }
}
LD
"${prefix}ld" -T test.ld -o demo entry.o --whole-archive document.a
readelf -SW demo | grep -E 'fixed61|data.rel.ro'
nm -n demo | grep -E 'vt_|__cxa_pure_virtual'
nm -n demo | grep -q ' R vt_other$'
nm -n demo | grep -q ' D vt_ostreams$'
! readelf -Wr demo | grep 'R_X86_64'
