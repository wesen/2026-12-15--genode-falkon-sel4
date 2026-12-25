#!/usr/bin/env bash
# Start one guest with a patched kernel, without disk and network.
#   03-guest.sh gcap     plain|debug   the tests of the module, from GENODE-069
#   03-guest.sh handover plain         speed and fairness, about a minute
#   03-guest.sh profile  plain         where the time of a call goes
# plain-experiment and debug-experiment are the kernels with the second patch.
# HANDOVER=0|1|2 selects how gcap wakes, for the tests. FAULT=name plants a fault in it.
# ONLY=free,chains measures only these situations. NAME=name names the log.
# ON=host CPUS=4-7 runs the guest on a computer prepared by 07-lend-qemu.sh, on these processors.
# LIMIT=60s ends a guest that hangs. OPTIONS=mitigations=off is added to the
# command line of the kernel. SMP=4,cores=2,threads=2 CPU=,topoext=on shows two threads for each core.
set -euo pipefail
what=${1:?gcap, handover or profile} kind=${2:?plain or debug, or one of them with -experiment}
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
level=4; [[ $kind != debug* ]] || level=7
image=$kernel/arch/x86/boot/bzImage root=$run/guest.cpio.gz
qemu=(timeout -k 5s "${LIMIT:-100s}" qemu-system-x86_64)
if [ -n "${ON:-}" ]; then
    there=genode-070/guest-$name
    rsync -a "$image" "$root" "$ON:$there/"
    image=$there/bzImage root=$there/guest.cpio.gz
    qemu=(ssh "$ON" timeout -k 5s "${LIMIT:-100s}" taskset -c "${CPUS:-4-7}" genode-070/qemu/run)
fi
options="console=ttyS0 rdinit=/init panic=1 oops=panic loglevel=$level ${OPTIONS:-} ${HANDOVER:+HANDOVER=$HANDOVER} ${ONLY:+ONLY=,$ONLY,} $([[ $kind = *-experiment ]] || echo MODES=2)"
[ -z "${ON:-}" ] || options="'$options'" # for the other shell
"${qemu[@]}" -accel kvm -cpu "host${CPU:-}" -m 2048M -smp "${SMP:-4}" -nodefaults -no-reboot \
    -nic none -display none -serial stdio -monitor none -kernel "$image" -initrd "$root" -append "$options" \
    < /dev/null > "$log" 2>&1 || echo "qemu ended with $?"
sed -i 's/\r$//' "$log"
grep -E "^(GCAP|HANDOVER|PROFILE|FLAW)|^line " "$log" || true
complaints='BUG:|BUG [a-z_]+ |KASAN: |WARNING: |unreferenced object|Oops|Kernel panic|INFO: (task|rcu)|turning off the locking'
if grep -qE "$complaints" "$log"; then
    echo "KERNEL complains:"; grep -E "$complaints" "$log" | cut -c1-160 | sort -u -k3 | head -5
    exit 1
fi
echo "KERNEL has no complaints"
