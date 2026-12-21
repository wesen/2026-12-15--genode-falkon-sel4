#!/bin/bash
# Run from the fork with the fresh 1920x1080 guest left by 41-viewport.py.
# Its pointer starts at centre and the Atlas address field is around y=220.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
grep -q '^PASS shell, Viz and JS agree' "$l/viewtest.log"
q 'mouse_move -360 -213' wait:1 'mouse_move 0 -8' wait:1 'mouse_button 1' wait:0.3 'mouse_button 0' wait:1 \
    'sendkey ctrl-a' wait:0.5 text:www.amazon.com wait:0.4 'sendkey ret'
# Use the same observation time as 35-mixed. Only capture the confirmed site.
sleep 28
python3 -B "$s/11-operator.py" "$name" inspect web_a > "$l/$name/amazon-status"
grep -E '("http"|"frame"|"loading"|"error")' "$l/$name/amazon-status"
grep -q '"address": "https://www.amazon.com/' "$l/$name/amazon-status"
grep -q '"frame": true' "$l/$name/amazon-status"
q shot:live-amazon
