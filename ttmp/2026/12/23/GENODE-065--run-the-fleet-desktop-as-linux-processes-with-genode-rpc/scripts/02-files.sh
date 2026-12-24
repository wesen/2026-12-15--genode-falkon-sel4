#!/bin/bash
# Copy files out of a Sculpt disk image without mounting it.
# usage: 02-files.sh IMAGE DIRECTORY PATH-IN-IMAGE...
set -euo pipefail
image=$(realpath "$1") dir=$2
shift 2
sector=$(/usr/sbin/sgdisk -i 3 "$image" 2>/dev/null | awk '/First sector:/{print $3}')
mkdir -p "$dir"
for path in "$@"; do
    out=$dir/$(basename "$path")
    /usr/sbin/debugfs -R "dump $path $out" "$image?offset=$((sector*512))" 2>/dev/null
    [[ -s $out ]] || { echo "missing in image: $path" >&2; exit 1; }
done
