#!/bin/sh
# Installed only in b61-stage/build/remote. GENODE-060 starts four SSH
# masters with ten sessions each. Pin a live job to one of 32 slots to
# limit each master to eight sessions, including concurrent long compiles.
set -u
dir=${0%/*}
n=0
while :; do
    slot=$(( ($$ + n) % 32 ))
    exec 9>"$dir/job$slot"
    if flock -n 9; then break; fi
    n=$((n + 1))
    if [ "$n" = 32 ]; then flock 9 || exit 1; break; fi
done
# Keep the lease in the shell. ssh closes extra file descriptors on entry.
/usr/bin/ssh -S "$dir/s$((slot % 4))" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 "$@"
exit $?
