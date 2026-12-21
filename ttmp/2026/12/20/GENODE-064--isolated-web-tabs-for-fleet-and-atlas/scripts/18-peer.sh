#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
origin=http://10.0.2.2:$(awk 'NR==1{print $2}' "$l/fixture.log")
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
# After 17-seed. Relative mouse movement is accelerated, so move in small steps.
view(){ q "mouse_move $1 0" wait:0.4 'mouse_button 1' wait:0.2 'mouse_button 0' wait:1; }
q url "$origin/read"
sleep 8
q shot:read
view 405
q url "$origin/empty"
sleep 8
q shot:peer
op inspect web_a
