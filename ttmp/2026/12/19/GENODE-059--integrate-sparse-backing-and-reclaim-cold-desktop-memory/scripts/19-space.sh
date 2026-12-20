#!/bin/bash
# Inspect allocated bytes on the local root filesystem, without following symlinks.
# Keep paths and output local. The 1 GiB reporting cut-off is for a GiB-level summary.
set -eu
out=$(realpath "$(dirname "$0")/../sources/local")
df -B1 /
du -x -B1 --max-depth=7 --threshold=1G / 2>"$out/du-errors.log" | \
   awk -F '\t' '{print $1 "\t" $2;fflush()}' > "$out/disk-allocated.tsv"
sort -nr "$out/disk-allocated.tsv" | head -30
wc -l "$out/du-errors.log"
df -B1 /
