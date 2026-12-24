#!/bin/bash
# After 47-product.sh and visual confirmation of the public Genode presentation.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
q 'mouse_move 0 -35' wait:1.5 'mouse_button 1' wait:0.3 'mouse_button 0'
sleep 18
python3 -B "$s/11-operator.py" "$name" inspect web_a > "$l/$name/watch-status"
grep -q '"address": "https://www.youtube.com/watch' "$l/$name/watch-status"
q shot:live-watch wait:24 shot:live-later
