#!/bin/bash
# Boot an image of this ticket in tmux, with one overlay per name. From the Genode checkout.
# A name that exists goes on with its files. Delete its .qcow2 to begin again.
# usage: 03-run.sh IMAGE-NAME RUN-NAME [DISPLAY]   DISPLAY is gtk or sdl for a window
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=$(realpath "$here/../sources/local")
boot=$(realpath "$here"/../../../17/GENODE-010--*/scripts/03-boot.sh)
image=$out/$1.img name=$2 display=${3:-none}
test -s "$image"
if [[ -e $out/$name.qcow2 ]]; then
    [[ $(qemu-img info "$out/$name.qcow2") == *"backing file: $image"* ]] || { echo "$name belongs to another image"; exit 1; }
fi
# All Fleet guests forward the same port and take this lock.
# A guest that was killed leaves its sockets. Remove them if nobody listens.
for socket in "../$name.sock" "../$name.operator"; do
    [[ ! -S $socket ]] || ss -xlH | grep -qE "[ /]$(basename "$socket" | sed 's/\./\\./') " || rm "$socket"
done
# The log of an earlier run would look like a finished boot.
: >"$out/$name.serial"
# The tmux server has an environment of its own.
tmux new-session -d -s "$name" -c "$PWD" -e DISPLAY="${DISPLAY:-}" -e XAUTHORITY="${XAUTHORITY:-}" \
  "umask 077; exec flock -n /tmp/genode-fleet.lock bash $boot $image $name $out/$name.qcow2 2 12288 memfd '' $display '' fleet >$out/$name.serial 2>&1"
for _ in $(seq 100); do
    if grep -aq 'Fleet ready packages=' "$out/$name.serial" 2>/dev/null && grep -aq 'DESK frame=1 ' "$out/$name.serial"; then
        echo "up after $SECONDS s"; exit 0
    fi
    tmux has-session -t "=$name" 2>/dev/null || { tail -5 "$out/$name.serial"; exit 1; }
    sleep 1
done
echo "not up after $SECONDS s"; tail -5 "$out/$name.serial"; exit 1
