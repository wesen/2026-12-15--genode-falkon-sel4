#!/bin/bash
# GENODE-011 control with revised renderer budget. Start directly at YouTube.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
ready(){ for ((i=0;i<100;i++));do grep -q "$1" "$l/$name.log" && return 0; sleep 1; done; echo "Timeout waiting for $1"; return 1; }
ready 'Fleet ready packages='
ready 'Tiles ready'
q 'sendkey f12'
op start web_a
ready 'web_browser content frame'
q 'sendkey meta_l-f' wait:1
q url https://www.youtube.com/
ready 'navigation origin=https://www.youtube.com'
sleep 45
q shot:yt
op inspect web_a
q url 'https://www.youtube.com/results?search_query=genode'
sleep 45
q shot:ytresults
op inspect web_a
