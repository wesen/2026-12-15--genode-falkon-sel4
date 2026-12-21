#!/bin/bash
# Replay the mixed browsing order with the revised split and no prior tab data.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op stop web_a
op start web_b
for ((i=0;i<100;i++)); do
    if grep -q 'web_b_ui.*web_browser content frame' "$l/$name.log";then break; fi
    sleep 1
done
q 'sendkey meta_l-f' wait:1
q url https://www.amazon.com/
sleep 28
q shot:second-home
q url 'https://www.amazon.com/s?k=notebook'
sleep 28
q shot:second-search
q url 'https://www.youtube.com/'
sleep 45
q shot:second-yt
q url 'https://www.youtube.com/results?search_query=genode'
sleep 45
q shot:second-results
op inspect web_b
