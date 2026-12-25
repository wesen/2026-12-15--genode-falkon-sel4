#!/usr/bin/env bash
# Start one guest without disk and network. The module is loaded there only.
#   04-guest.sh suite  plain          the tests that come with caprpc, scheduler and device
#   04-guest.sh costs  plain          what one call costs, by mechanism
#   04-guest.sh stress plain|debug    tries to break the module
#   04-guest.sh binder plain|debug    can Binder do what Genode needs
#   04-guest.sh gcap   plain|debug    the same questions to our own module, and many more
# FAULT=name plants a fault in gcap, see 09-plant-fault.py. NAME=name names the log.
# PATCHES="01 02" applies these files of scripts/patches to a copy of sources/caprpc.
set -euo pipefail
what=${1:?suite, costs, stress, binder or gcap} kind=${2:?plain or debug}
ticket=$(realpath "$(dirname "$0")/..")
kernel=$ticket/sources/local/kernel-$kind
run=$ticket/sources/local/run-${NAME:-$what-$kind}
log=$ticket/sources/runs/${NAME:-$what-$kind}.log
rm -rf "${run:?}"; mkdir -p "$run" "$(dirname "$log")"
cp -r "$ticket/sources/caprpc" "$run/caprpc"
cd "$run/caprpc"
for number in ${PATCHES:-}; do patch -s -p1 < "$(ls "$ticket/scripts/patches/$number"-*.patch)"; done
cp -r "${GCAP:-$ticket/sources/gcap}" "$run/gcap" # GCAP=directory tests another version
[ -z "${FAULT:-}" ] || python3 -I "$ticket/scripts/09-plant-fault.py" "$FAULT" "$run/gcap/gcap.c"
# Only for pahole. Elsewhere this path would hide the libbpf of the system from the archive.
pahole=$ticket/sources/local/pahole/usr
kernel_make() { PATH=$pahole/bin:$PATH LD_LIBRARY_PATH=$pahole/lib/x86_64-linux-gnu make -s "$@" > "$run/module.log" 2>&1 || { cat "$run/module.log"; exit 1; }; }
kernel_make module KBUILD="$kernel"
kernel_make -C "$kernel" M="$run/gcap" modules
if [ "$what" = suite ]; then
    make -s guest DEVICE=1 KBUILD="$kernel" > "$run/guest.log" 2>&1 || { tail -20 "$run/guest.log"; exit 1; }
    cp build/guest.cpio.gz "$run/"
else
    mkdir -p "$run/root/kmod" "$run/root/dev" "$run/root/proc" "$run/root/sys"
    gcc -O2 -g -std=gnu11 -Wall -Wextra -static -pthread -I include -I "$run/gcap" "$(ls "$ticket"/scripts/*-"$what".c)" -o "$run/root/init"
    cp kmod/caprpc.ko "$run/gcap/gcap.ko" "$run/root/kmod/"
    (cd "$run/root" && find . | cpio -o -H newc --quiet | gzip -1) > "$run/guest.cpio.gz"
fi
level=4; [ "$kind" = plain ] || level=7
image=$kernel/arch/x86/boot/bzImage root=$run/guest.cpio.gz
qemu=(timeout -k 5s "${LIMIT:-100s}" qemu-system-x86_64)
options="console=ttyS0 rdinit=/init panic=1 oops=panic loglevel=$level"
if [ -n "${ON:-}" ]; then # a computer prepared by 07-lend-qemu.sh of GENODE-070
    there=genode-070/guest-${NAME:-$what-$kind}
    rsync -a "$image" "$root" "$ON:$there/"
    image=$there/bzImage root=$there/guest.cpio.gz options="'$options'"
    qemu=(ssh "$ON" timeout -k 5s "${LIMIT:-100s}" taskset -c "${CPUS:-4-7}" genode-070/qemu/run)
fi
"${qemu[@]}" -accel kvm -cpu host -m 2048M -smp 4 -nodefaults -no-reboot \
    -nic none -display none -serial stdio -monitor none -kernel "$image" -initrd "$root" -append "$options" \
    < /dev/null > "$log" 2>&1 || echo "qemu ended with $?"
sed -i 's/\r$//' "$log"
[ "$what" != suite ] || python3 qemu/verify.py "$log" || true
grep -E "^(COST|STRESS|BINDER|GCAP)|_PASS|_FAIL|not true" "$log" || true
# The programs cannot see what the kernel complains about.
complaints='BUG:|BUG [a-z_]+ |KASAN: |WARNING: |unreferenced object|Oops|Kernel panic|INFO: (task|rcu)|turning off the locking'
if grep -qE "$complaints" "$log"; then
    echo "KERNEL complains:"; grep -E "$complaints" "$log" | cut -c1-160 | sort -u -k3 | head -5
    exit 1
fi
echo "KERNEL has no complaints"
