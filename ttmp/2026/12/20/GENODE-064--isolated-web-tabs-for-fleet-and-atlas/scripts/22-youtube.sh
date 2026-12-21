#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
origin=http://10.0.2.2:$(awk 'NR==1{print $2}' "$l/fixture.log")
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
q url https://www.youtube.com/
sleep 45
q shot:yt
q url 'https://www.youtube.com/results?search_query=genode'
sleep 45
q shot:ytresults
