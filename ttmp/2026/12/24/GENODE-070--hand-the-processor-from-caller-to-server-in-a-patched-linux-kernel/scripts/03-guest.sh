#!/usr/bin/env bash
# Start one guest with a patched kernel, without disk and network.
#   03-guest.sh gcap     plain|debug   the tests of the module, from GENODE-069
#   03-guest.sh handover plain         speed and fairness, about a minute
#   03-guest.sh profile  plain         where the time of a call goes
# HANDOVER=0|1|2 selects how gcap wakes, for the tests. FAULT=name plants a fault in it.
# ONLY=free,chains measures only these situations. NAME=name names the log. LIMIT=60s ends a guest that hangs.
set -euo pipefail
what=${1:?gcap, handover or profile} kind=${2:?plain or debug}
ticket=$(realpath "$(dirname "$0")/..")
base=$(realpath "$ticket"/../GENODE-069--*)
kernel=$ticket/sources/local/kernel-$kind
name=${NAME:-$what-$kind}
run=$ticket/sources/local/run-$name
log=$ticket/sources/runs/$name.log
rm -rf "${run:?}"; mkdir -p "$run/root/"{kmod,dev,proc,sys} "$(dirname "$log")"
cp -r "$base/sources/gcap" "$run/gcap"
[ -z "${FAULT:-}" ] || python3 -I "$base/scripts/09-plant-fault.py" "$FAULT" "$run/gcap/gcap.c"
pahole=$base/sources/local/pahole/usr
PATH=$pahole/bin:$PATH LD_LIBRARY_PATH=$pahole/lib/x86_64-linux-gnu \
    make -s -C "$kernel" M="$run/gcap" CC=gcc-12 modules > "$run/module.log" 2>&1 || { cat "$run/module.log"; exit 1; }
program=$(find "$ticket/scripts" "$base/scripts" -name "[0-9]*-$what.c" -print -quit)
gcc -O2 -g -std=gnu11 -Wall -Wextra -static -pthread -I "$run/gcap" "$program" -o "$run/root/init"
cp "$run/gcap/gcap.ko" "$run/root/kmod/"
(cd "$run/root" && find . | cpio -o -H newc --quiet | gzip -1) > "$run/guest.cpio.gz"
level=4; [ "$kind" = plain ] || level=7
timeout -k 5s "${LIMIT:-100s}" qemu-system-x86_64 -accel kvm -cpu host -m 2048M -smp 4 -nodefaults -no-reboot \
    -nic none -display none -serial stdio -monitor none -kernel "$kernel/arch/x86/boot/bzImage" -initrd "$run/guest.cpio.gz" \
    -append "console=ttyS0 rdinit=/init panic=1 oops=panic loglevel=$level ${HANDOVER:+HANDOVER=$HANDOVER} ${ONLY:+ONLY=,$ONLY,}" \
    < /dev/null > "$log" 2>&1 || echo "qemu ended with $?"
sed -i 's/\r$//' "$log"
grep -E "^(GCAP|HANDOVER|PROFILE)|^line " "$log" || true
complaints='BUG:|BUG [a-z_]+ |KASAN: |WARNING: |unreferenced object|Oops|Kernel panic|INFO: (task|rcu)|turning off the locking'
if grep -qE "$complaints" "$log"; then
    echo "KERNEL complains:"; grep -E "$complaints" "$log" | cut -c1-160 | sort -u -k3 | head -5
    exit 1
fi
echo "KERNEL has no complaints"
