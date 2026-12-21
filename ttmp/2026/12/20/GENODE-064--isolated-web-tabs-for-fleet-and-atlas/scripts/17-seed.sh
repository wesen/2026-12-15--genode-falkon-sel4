#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
origin=http://10.0.2.2:$(awk 'NR==1{print $2}' "$l/fixture.log")
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
q shot:loaded 'mouse_move 0 -270' wait:0.4 'mouse_button 1' wait:0.2 'mouse_button 0' wait:1
q url "$origin/seed"
sleep 8
q shot:seed
op inspect web_a
