#!/bin/bash
# Compare the exact JS executables in two built disks, without running a guest.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d "$s/../sources/local/compare-XXXXXXXX")
for disk; do
    file=$tmp/worker
    sector=$(sgdisk -i 3 "$disk"|awk '/First sector:/ {print $3}')
    debugfs -R 'cat /depot/lab/bin/x86_64/js_service/local/js_service' "$disk?offset=$((512*sector))" 2>/dev/null >"$file"
    sha256sum "$disk"|cut -d' ' -f1
    printf 'js_service '
    sha256sum "$file"|cut -d' ' -f1
    readelf -WlS "$file" |grep -E '^  LOAD +|\] \.(eh_frame|gcc_except_table) +' |sed 's/ *$//'
    strings "$file" |grep -E '^ICU (mapping|open|initialization)$|^JSHEAP ' || true
done
