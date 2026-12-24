#!/bin/bash
# Select the audited, booted, Qt-free candidate. Retain all prior disks until the launcher passes.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
cd "$l"
for id in web64 web65 web66 web67;do
    if tmux has-session -t "=g64-$id" 2>/dev/null;then exit 1;fi
done
test -e candidate.img && test -e desktop.img
grep -q '^PASS$' candidate.log
grep -q '^PASS$' webtest.log
grep -q '^PASS$' viewtest.log
grep -q '^PASS$' replay.log
grep -q '^PASS$' media67.log
grep -q '^PASS$' times67.log
sha=$(awk '/  .*candidate.img$/{print $1}' candidate.log)
test "${#sha}" = 64
printf '%s  %s\n' "$sha" candidate.img | sha256sum -c -
qemu-img info --backing-chain candidate.img
for file in desktop.img desktop.img.sha256;do mv "$file" "web66/$file";done
mv candidate.img desktop.img
mv candidate.img.sha256 desktop.img.sha256
printf '%s  desktop.img\n' "$sha" >../desktop.sha256
cp desktop.img.sha256 ../desktop-modules.sha256
sha256sum -c ../desktop.sha256
