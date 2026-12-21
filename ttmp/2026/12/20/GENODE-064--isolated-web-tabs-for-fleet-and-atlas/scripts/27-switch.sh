#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
for job in singlemore sizepack;do
  while tmux has-session -t "=g64-$job" 2>/dev/null;do sleep 3;done
  grep '^PASS$' "$l/$job.log"
done
bash "$s/03-guest.sh" single65 quit
flock -w30 /tmp/genode-fleet.lock true
exec bash "$s/03-guest.sh" size65 boot "$l/size.img" 16384
