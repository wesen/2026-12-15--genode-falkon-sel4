#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
origin=http://10.0.2.2:$(awk 'NR==1{print $2}' "$l/fixture.log")
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
# B is selected after 18-peer. Verify its identity survives retirement of A.
op stop web_a
op inspect web_b
q 'sendkey meta_l-f' wait:1 shot:zoom
q url https://www.amazon.com/
sleep 24
q shot:amazon
op inspect web_b
