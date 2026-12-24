#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
# Continue at the last mouse position in 45-address.sh. Target the search
# field under the HTML toolbar and wait as long as the earlier keyboard trial.
if [[ ${2:-} != adjust ]];then q 'mouse_move 8 37' wait:1 'mouse_move 0 -16' wait:1;fi
q 'mouse_move 0 9' wait:1 'mouse_button 1' wait:0.3 'mouse_button 0' wait:1 text:notebook wait:2 shot:search-entry 'sendkey ret'
sleep 19
python3 -B "$s/11-operator.py" "$name" inspect web_a >"$l/$name/search-status"
grep -q '"address": "https://www.amazon.com/s' "$l/$name/search-status"
q shot:live-search
