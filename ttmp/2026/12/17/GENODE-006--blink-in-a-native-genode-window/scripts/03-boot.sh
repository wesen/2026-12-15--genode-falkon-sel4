#!/bin/bash
# Boot from the Genode source tree. Keep each writable overlay private to QEMU.
set -euo pipefail
image=$1
name=$2
ticket=$(cd "$(dirname "$0")/.." && pwd)
test -s "$image"
test ! -e "../$name.sock"
exec qemu-system-x86_64 -machine q35,accel=kvm -cpu host \
    -smp 1 -m 8192 -vga none -device VGA,xres=1024,yres=768 \
    -drive file="$image",format=raw,snapshot=on -nic user,model=e1000 \
    -serial stdio -display none -monitor unix:../"$name".sock,server=on,wait=off
