#!/bin/bash
# Smoke-test packaging with the GENODE-010 split binary (its native toolbar remains).
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
for ((i=0;i<100;i++));do
    if grep -q 'Fleet ready packages=' "$l/$name.log" && grep -q 'Tiles ready' "$l/$name.log";then break;fi
    sleep 1
done
grep 'Fleet ready packages=' "$l/$name.log"
bash "$s/03-guest.sh" "$name" 'sendkey f12'
op start web_a
op start web_b
op install tasks
op start tasks
for ((i=0;i<100;i++));do
    if [[ $(grep -c 'navigation origin=https://genode.org' "$l/$name.log") -ge 2 ]];then break;fi
    sleep 1
done
op inspect web_a
bash "$s/03-guest.sh" "$name" shot:pair
