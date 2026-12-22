#!/bin/bash
# Final comparison against a silent stream with a known frame count.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
port=$(awk '/^port /{print $2}' "$l/media.log")
test -n "$port"
offset=$(wc -l <"$l/media.log")
python3 -B "$s/11-operator.py" "$name" restart web_a "http://10.0.2.2:$port/"
sleep 30
tail -n "+$((offset+1))" "$l/media.log" |grep '^/stats/' > "$l/$name/media-stats"
grep '^/stats/ended/10000/240/' "$l/$name/media-stats"
bash "$s/03-guest.sh" "$name" shot:source-media
python3 -B "$s/11-operator.py" "$name" stop web_a
