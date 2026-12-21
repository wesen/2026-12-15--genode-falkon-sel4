#!/bin/bash
# No screen capture on the single-process diagnostic build.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
for page in 'https://www.youtube.com/' 'https://www.youtube.com/results?search_query=genode' 'https://www.amazon.com/'; do
    bash "$s/03-guest.sh" "$name" url "$page"
    sleep 60
    rg 'probe nav=.*(timing_ms|event=stop|event=finish|console)|requests resources: ram' "$l/$name.log" |tail -4
done
