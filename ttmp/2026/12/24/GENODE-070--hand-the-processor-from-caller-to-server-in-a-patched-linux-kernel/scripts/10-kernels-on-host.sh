#!/usr/bin/env bash
# The same mechanisms and the same processor with different kernels, as guests on HOST:
# the kernel of its distribution, and ours. Needs 07-lend-qemu.sh and ~/genode-070/costs9.cpio.gz (09-costs-as-guest.c).
#   10-kernels-on-host.sh HOST
set -euo pipefail
host=${1:?host}
out=$(realpath "$(dirname "$0")/../sources/runs")
rsync -a "$(dirname "$out")/local/kernel-plain/arch/x86/boot/bzImage" "$host:genode-070/bzImage-plain"
go() { # name processors kernel
    ssh "$host" "timeout -k 5s 70s taskset -c $2 genode-070/qemu/run -accel kvm -cpu host,topoext=on -m 2048M -smp 4,cores=2,threads=2 -nodefaults -no-reboot \
        -nic none -display none -serial stdio -monitor none -kernel $3 -initrd genode-070/costs9.cpio.gz \
        -append 'console=ttyS0 rdinit=/init panic=1 loglevel=3'" < /dev/null 2>&1 | sed 's/\r$//' > "$out/kernels-$1.log"
}
go ubuntu 4-7 'genode-070/ubuntu/x/boot/vmlinuz-*' &
go ours 8-11 genode-070/bzImage-plain &
wait
for n in ubuntu ours; do echo "== $n as a guest"; grep -E "KERNEL|SWITCH|COST" "$out/kernels-$n.log" | grep -v busy | sort -u -k1,3; done
