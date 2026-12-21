#!/bin/bash
# Observe the GENODE-009 embedder on the Fleet deployment via serial only.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
for ((i=0;i<100;i++));do
    if grep -q 'Fleet ready packages=' "$l/$name.log" && grep -q 'Tiles ready' "$l/$name.log";then break;fi
    sleep 1
done
grep 'Fleet ready packages=' "$l/$name.log"
q 'sendkey f12'
op start web_a
for ((i=0;i<100;i++));do
    if grep -q 'web_browser content frame' "$l/$name.log";then break;fi
    sleep 1
done
op inspect web_a
q url https://www.nytimes.com/
sleep 45
op inspect web_a
rg 'web_browser (started|navigation|content frame)|[Ff]atal' "$l/$name.log" |tail -9
