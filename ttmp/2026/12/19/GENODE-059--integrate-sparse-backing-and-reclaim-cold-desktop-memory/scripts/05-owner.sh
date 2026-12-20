#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=$(realpath "$here/../sources/local")
p=$(realpath "$here"/../../GENODE-053--*/scripts)
prior=$(realpath "$here"/../../GENODE-055--*/sources/local)
layout=$(realpath "$here"/../../GENODE-056--*/sources/local/tables.ld)
name=$1
flags="-DFLEET_HEAP -DFLEET_TRIM -DFLEET_CAPACITY -DFLEET_NATIVE -DFLEET_PAGED_TABLES -DFLEET_RECLAIM"
doc="$prior/libdocument.a"
for option in "${@:2}";do
 case "$option" in
 data) flags+=" -DFLEET_DATA";doc="$out/gin.a";;
 fine) flags+=" -DFLEET_FINE_PA";;
 test) flags+=" -DFLEET_RECLAIM_TEST";;
 *) exit 1;;
 esac
done
pool=repos/gems/experiments/blink/pool/pool.cc
touch "$pool"
trap 'touch "$pool"' EXIT
bash "$p/01-build.sh" --output "$out" "$name" blink_window LD_SCRIPT_DYN="$layout" \
  DOCUMENT="$doc" "CC_OPT_main=$flags"
grep -aq 'RET59 ' "$out/$name.blink_window"
