#!/bin/bash
# Put known mistakes into a copy of base-linux. The memory test has to fail for each of them.
# usage: 06-memory-mutations.sh WORK-DIRECTORY [NAME] (run from the checkout, NAME selects one mistake)
set -euo pipefail
here=$(dirname "$(realpath "$0")") w=$(realpath -m "$1")
mkdir -p "$w"
rm -rf "$w/base-linux"; cp -r repos/base-linux "$w/base-linux"
map=src/lib/base/region_map_mmap.cc
only=${2:-}
try() { # name file old new
    [[ -z $only || $only == "$1" ]] || return 0
    cp -r repos/base-linux/. "$w/base-linux/"
    python3 - "$w/base-linux/$2" "$3" "$4" <<'PY'
import sys
path, old, new = sys.argv[1:]
text = open(path).read()
assert text.count(old) == 1, (text.count(old), old)
open(path, 'w').write(text.replace(old, new))
PY
    BASE_LINUX=$w/base-linux "$here/01-build.sh" "$w/build" core lib/ld init test/managed_ds >"$w/$1.build" 2>&1 || { echo "$1: build failed"; return; }
    if SECONDS_MAX=6 "$here/05-memory-test.sh" "$w/build" "$w/$1" >"$w/$1.out" 2>&1; then echo "$1: NOT DETECTED"
    else echo "$1: detected after: $(grep -E 'OK' "$w/$1.log" | tail -1 | sed 's/.*\] //')"; fi
}
try offset_added_to_address $map 'true, base + region.start(),' 'true, base + region.start() + region.offset(),'
try no_check_under_lock $map 'if (region.used() && permitted(region)) {' 'if (false && region.used() && permitted(region)) {'
try fault_type_ignored src/lib/base/thread_env.cc '(err & WRITE) ? Type::WRITE' '(err & WRITE) ? Type::READ'
try handler_on_primary_stack src/lib/syscall/linux_syscalls.h '(void (*)(int))(void *)handler, SA_SIGINFO)' '(void (*)(int))(void *)handler, SA_SIGINFO | SA_ONSTACK)'
