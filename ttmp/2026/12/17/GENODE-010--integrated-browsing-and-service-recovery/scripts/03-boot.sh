#!/bin/bash
# Boot in the Genode worktree. A named qcow2 overlay also permits a cold boot.
set -euo pipefail
# Interactive shortcut from the lab directory (try-web [vCPUs]).
# The two/three-argument form keeps the original headless monitor interface.
cpus=2
display=none
runner=()
if (( $# < 2 )); then
    cpus=${1:-$cpus}
    [[ $cpus =~ ^([1-9]|1[0-6])$ ]] || {
        echo "Usage: try-web [vCPUs 1..16]" >&2
        exit 2
    }
    cd "$(dirname "$0")/source"
    image=../desk-observed.img
    name=web
    display=gtk
    runner=(tmux -L sculpt-web new-session -d -s web --)
else
    image=$1
    name=$2
fi
test -s "$image"
test ! -e "../$name.sock"
drive="file=$image,format=raw,snapshot=on"
if [[ -n ${3:-} ]]; then
    if [[ ! -f $3 ]]; then
        qemu-img create -f qcow2 -F raw -b "$(realpath "$image")" "$3"
    fi
    drive="file=$3,format=qcow2"
fi
exec "${runner[@]}" qemu-system-x86_64 -machine q35,accel=kvm -cpu host \
    -smp "$cpus" -m 8192 -vga none -device VGA,xres=1920,yres=1080 \
    -drive "$drive" -nic user,model=e1000 \
    -serial stdio -display "$display" -monitor unix:../"$name".sock,server=on,wait=off
