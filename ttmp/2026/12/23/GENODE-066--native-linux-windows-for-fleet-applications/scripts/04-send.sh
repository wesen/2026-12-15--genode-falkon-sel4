#!/bin/bash
# Send the prepared tree and the compiler to a faster machine. Run from the checkout.
# usage: 04-send.sh HOST
set -euo pipefail
local=$(dirname "$(realpath "$0")")/../sources/local host=$1
node=$(realpath "$(command -v node)")
{ cat "$local/compiler.list"; echo "$node"; } | tar -C / -c --no-recursion --files-from <(sed 's|^/||' "$local/compiler.list"; echo "${node#/}") |
    zstd -q -T4 -6 | ssh "$host" 'tar -C genode-066/root -x --zstd; echo compiler sent' &
sed 's|^/||' "$local/source.list" | tar -C / -c --no-recursion --files-from - |
    zstd -q -T4 -9 | ssh "$host" 'tar -C genode-066/root -x --zstd; echo sources sent' &
tar -C / -c "${PWD#/}"/{repos/gems/experiments/{blink,native_html,services,web_browser},depot/cproc,build/{headless-lab,blink,native-v8,python}} |
    zstd -q -T2 -6 | ssh "$host" 'tar -C genode-066/root -x --zstd; echo tree sent' &
wait
