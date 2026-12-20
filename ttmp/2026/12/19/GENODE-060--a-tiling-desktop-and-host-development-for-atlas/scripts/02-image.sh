#!/bin/bash
# Copy a Fleet image and replace files in its third partition. Paths are relative to
# /depot/lab unless they begin with a slash.
# usage: 02-image.sh TEMPLATE NAME [raw/fleet/local/index.html=FILE ...]
set -euo pipefail
out=$(realpath "$(dirname "$(realpath "$0")")/../sources/local")
template=$(realpath "$1") name=$2
shift 2
[[ $name =~ ^[a-zA-Z0-9_]+$ && ! -e $out/$name.img ]]
work=$(mktemp -d "$out/work.XXXXXXXX")
trap 'rm -f "$work/volume" "$work/readback"; rmdir "$work"' EXIT
part=$(sgdisk -i 3 "$template")
start=$(awk '/First sector:/ {print $3}' <<<"$part")
sectors=$(awk '/Partition size:/ {print $3}' <<<"$part")
dd if="$template" of="$work/volume" bs=1M iflag=skip_bytes,count_bytes skip=$((512*start)) count=$((512*sectors)) conv=sparse status=none
for pair in "$@"; do
    dest=${pair%%=*} file=$(realpath "${pair#*=}")
    [[ $dest == /* ]] || dest=/depot/lab/$dest
    # debugfs reports an existing directory as an error and goes on.
    dir=
    for part in $(dirname "$dest" | tr / ' '); do
        dir+=/$part
        debugfs -w -R "mkdir $dir" "$work/volume" >/dev/null 2>&1
    done
    debugfs -w -R "rm $dest" "$work/volume" 2>/dev/null
    debugfs -w -R "write $file $dest" "$work/volume" >/dev/null 2>&1
    debugfs -R "dump $dest $work/readback" "$work/volume" 2>/dev/null
    cmp "$file" "$work/readback"
    echo "$(sha256sum <"$file" | cut -c1-16) $dest"
done
e2fsck -fn "$work/volume" >/dev/null 2>&1 || { echo "the volume is not clean" >&2; exit 1; }
cp --sparse=always "$template" "$out/$name.img"
dd if="$work/volume" of="$out/$name.img" bs=1M oflag=seek_bytes seek=$((512*start)) conv=notrunc status=none
sha256sum "$out/$name.img" | cut -c1-64
