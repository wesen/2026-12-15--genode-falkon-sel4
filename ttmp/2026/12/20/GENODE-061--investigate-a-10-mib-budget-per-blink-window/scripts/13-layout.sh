#!/bin/bash
# Confirm this Genode cross-linker's READONLY behavior on local and external pointers.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tools=$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86
dir=$here/../sources/local/layout-test
mkdir -p "$dir"
cd "$dir"
cat > pointer.cc <<'SOURCE'
static int local;
extern int other;
extern int *const known = &local;
extern int *const dynamic = &other;
SOURCE
cat > placement.ld <<'RULES'
SECTIONS {
  .fixed (READONLY) : { *(.data.rel.ro.local*) }
  .late : { *(.data.rel.ro*) }
}
RULES
"$tools-g++" -fPIC -fdata-sections -O2 -c pointer.cc
"$tools-ld" -r -T placement.ld pointer.o -o result.o
readelf -SW result.o | grep -E ' (\.fixed|\.late) '
readelf -SW result.o | awk '/ \.fixed /{a=($9=="A")} / \.late /{b=($9=="WA")} END{exit !(a && b)}'
