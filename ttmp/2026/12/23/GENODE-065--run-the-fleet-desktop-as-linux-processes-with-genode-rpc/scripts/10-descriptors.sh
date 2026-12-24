#!/bin/bash
# Count the descriptors of core by kind and the sizes of its memory files.
# usage: 10-descriptors.sh RUN-DIRECTORY (default: $RUN of 07-desktop.sh)
run=$(realpath "${1:-$RUN}")
for p in $(pgrep -x core); do [[ $(readlink "/proc/$p/cwd") == "$run" ]] && core=$p; done
cd "/proc/${core:?core is not running in $run}/fd"
echo "descriptors by kind:"
for f in *; do readlink "$f"; done | sed -E 's/[:(].*//; s,^/.*,file,' | sort | uniq -c | sort -rn
echo "memory files by size:"
for f in *; do
    if [[ $(readlink "$f") == /memfd:* ]]; then stat -L -c %s "$f"; fi
done | sort -n | uniq -c | sort -rn | head -12
