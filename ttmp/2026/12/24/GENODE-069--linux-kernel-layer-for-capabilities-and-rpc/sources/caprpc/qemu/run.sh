#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
img=$1
[[ -r "$img" ]] || { echo "Set KERNEL=/path/to/6.18.x/bzImage or run make kernel LINUX=... first" >&2; exit 2; }
case "${ACCEL:-tcg}" in
    kvm) machine=(-accel kvm -cpu host);;
    tcg) machine=(-accel tcg -cpu max);;
    *) echo "ACCEL must be kvm or tcg" >&2; exit 2;;
esac
mkdir -p build
timeout -k 5s "${QEMU_TIMEOUT:-300s}" qemu-system-x86_64 "${machine[@]}" \
    -m 1024M -smp 2 -nodefaults -no-reboot -nic none -display none \
    -serial stdio -monitor none -kernel "$img" -initrd build/guest.cpio.gz \
    -append "console=ttyS0 rdinit=/init panic=1 oops=panic loglevel=4" \
    2>&1 | tee build/guest.log
python3 qemu/verify.py build/guest.log
