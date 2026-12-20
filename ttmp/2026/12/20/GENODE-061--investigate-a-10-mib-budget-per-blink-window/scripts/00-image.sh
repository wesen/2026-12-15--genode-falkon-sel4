#!/usr/bin/env bash
# Read the actual files in the retained image without mounting or changing it.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
src=$(realpath "$here"/../../../19/GENODE-060--*/sources/local/mem62.img)
out="$here/../sources/local"
mkdir -p "$out"
work=$(mktemp -d "$out/elf.XXXXXXXX")
trap 'rm -f "$work/file"; rmdir "$work"' EXIT
vol="$src?offset=$((512*$(sgdisk -i 3 "$src" | awk '/First sector:/ {print $3}')))"
printf 'source %s\n' "$(git rev-parse HEAD)"
printf 'mem62.img %s\n' "$(sha256sum <"$src"|cut -d' ' -f1)"
get() {
  debugfs -R "dump $1 $work/file" "$vol" 2>/dev/null
  test -s "$work/file"
  echo "$1 $(stat -c %s "$work/file") $(sha256sum <"$work/file"|cut -d' ' -f1)"
  if [[ $1 != *.html ]]; then
    readelf -dW "$work/file" | awk '/NEEDED/ {print " needs", $5}'
    readelf -lW "$work/file" | awk '$1=="LOAD" && /W/ {print}'
    if [[ $1 == */blink_window ]]; then
      readelf -SW "$work/file" | grep -E ' (\.data|\.bss|\.got|\.init_array|\.rela.dyn|\.eh_frame)'
    fi
  fi
  rm "$work/file"
}
get /depot/lab/raw/fleet/local/index.html
get /depot/lab/bin/x86_64/blink_window/local/blink_window
get /depot/lab/raw/fleet/local/worker_libc.lib.so
lib=/depot/cproc/bin/x86_64
for name in expat nss3 stdcxx; do get "$lib/$name/2026-10-27/$name.lib.so"; done
get "$lib/libc/2026-10-27-a/libm.lib.so"
get "$lib/vfs/2026-10-22/vfs.lib.so"
