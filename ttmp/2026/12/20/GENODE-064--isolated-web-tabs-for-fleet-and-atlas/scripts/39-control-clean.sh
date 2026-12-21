#!/bin/bash
# Only control runs in GENODE-064. Do not touch the retained inputs or release.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
test "$(basename "$PWD")" = g64
test "$(git branch --show-current)" = genode-064-tabs
test -s "$l/size65.log" && grep '^PASS$' "$l/mixed65.log"
test -s "$l/single65.log" && grep '^PASS$' "$l/singlemore.log"
df -h .
targets=("$l"/{control64,stage64,stage65,size65,single65}/session.qcow2
    "$l"/{early,single,size}.img "$l/comparison/volume")
for id in control64 stage64 stage65 size65 single65;do
    test ! -S "../$id.sock"
    if tmux has-session -t "=g64-$id" 2>/dev/null; then exit 1; fi
    qemu-img info --backing-chain "$l/$id/session.qcow2" |grep -E 'file format|backing file:'
done
profiles=()
for name in chromepath chromepath2;do
    p=$(cat "$l/$name")
    [[ $p =~ ^/home/manuel/snap/chromium/common/g64-stock\.[[:alnum:]]{8}$ ]]
    [[ -d $p && ! -L $p ]]
    if [[ -L $p/SingletonLock ]];then
        lock=$(readlink "$p/SingletonLock")
        pid=${lock##*-}
        [[ "$pid" =~ ^[0-9]+$ && ! -e /proc/$pid ]]
    fi
    if ps -C chrome -C chromium -o args= |grep -Fq -- "$p";then exit 1; fi
    profiles+=("$p")
done
du -sch "${targets[@]}" "${profiles[@]}"
if lsof -t -- "$l"/{early,single,size}.img 2>/dev/null |grep .; then exit 1; fi
if [[ ${1:-} == clean ]]; then
    for file in "${targets[@]}";do test -f "$file" && unlink "$file"; done
    for profile in "${profiles[@]}";do rm -r -- "$profile"; done
    df -h .
fi
