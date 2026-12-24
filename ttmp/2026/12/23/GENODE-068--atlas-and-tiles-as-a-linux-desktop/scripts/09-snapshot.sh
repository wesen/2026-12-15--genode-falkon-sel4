#!/bin/bash
# Processes, memory and filters of the desktop with five applications.
# usage: 09-snapshot.sh CHECKOUT DIRECTORY
root=$(realpath "$1"); mkdir -p "$2"; out=$(realpath "$2") screen=${SCREEN:-295}
. "$(dirname "$(realpath "$0")")/desktop.sh"
sleep 2; group=$(find /sys/fs/cgroup/user.slice -maxdepth 8 -name "fleet-$n.scope" 2>/dev/null | head -1)
total=0; programs=0
for g in "$group"/*/; do
    name=$(basename "$g") anon=$(awk '/^(anon|shmem|kernel) / {s += $2} END {printf "%.1f", s / 1048576}' "$g/memory.stat")
    echo "$name: $anon MiB of $(awk '{print $1 == "max" ? "any" : $1 / 1048576}' "$g/memory.max"), $(wc -l < "$g/cgroup.procs") processes"
    total=$(echo "$total + $anon" | bc); programs=$((programs + $(wc -l < "$g/cgroup.procs")))
done
echo "together: $total MiB, $programs processes"
# Node started before its group existed, so its group shows too little.
for pid in $(cat "$group/host/cgroup.procs"); do
    echo "$(cat /proc/$pid/comm): $(awk '/^Private_(Clean|Dirty)/ {s += $2} /^Swap:/ {w = $2} END {printf "%.1f and swapped %.1f", s / 1024, w / 1024}' /proc/$pid/smaps_rollup) MiB private"
done
finish
