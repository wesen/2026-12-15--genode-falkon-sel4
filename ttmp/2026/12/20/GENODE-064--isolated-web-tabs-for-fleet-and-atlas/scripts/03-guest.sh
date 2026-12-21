#!/bin/bash
# Run in the g64 worktree. Use a transient snapshot, or an explicit disposable overlay.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$(realpath "$s/../sources/local")
ten=$(echo "$s"/../../../17/GENODE-010--*/scripts)
mon=$(echo "$s"/../../../17/GENODE-006--*/scripts/04-monitor.py)
name=$1; shift
[[ $name =~ ^[a-z][a-z0-9_]+$ ]]
case "$1" in
  boot)
    mkdir "$l/$name"
    test ! -e "../$name.sock" && test ! -e "../$name.operator" || exit 1
    exec flock -n /tmp/genode-fleet.lock bash "$ten/03-boot.sh" "$2" "$name" \
       "$l/$name/session.qcow2" 2 "${3:-12288}" memfd '' "${4:-none}" '' "${5:-fleet}" ;;
  url)
    exec python3 -B "$mon" --frames "$l/$name" "$name" 'sendkey ctrl-l' wait:0.4 "text:$2" wait:0.4 'sendkey ret' ;;
  *)
    exec python3 -B "$mon" --frames "$l/$name" "$name" "$@" ;;
esac
