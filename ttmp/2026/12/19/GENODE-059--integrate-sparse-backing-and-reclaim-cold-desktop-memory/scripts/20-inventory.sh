#!/bin/bash
set -eu
here=$(dirname "$(realpath "$0")")
root=$(realpath "$here/../../../../../..")
lab=/home/manuel/code/others/sculpt-lab
cd "$lab"
for p in genode-26.10 html-control source;do
    du -x -B1 --max-depth=1 --threshold=200M "$p"/{build,depot} 2>/dev/null |sort -nr
done
du -x -B1 -d2 --threshold=100M source/depot/cproc |sort -rn
du -x -B1 -d2 --threshold=100M source/build |sort -rn
find "$root"/ttmp/2026/12/ -path '*/sources/local/*' -type f -size +32M -printf '%b\t%p\n' |sort -nr > "$here/../sources/local/large-files.tsv"
find "$lab" -xdev -name .git -prune -print > "$here/../sources/local/build-vcs.txt"
