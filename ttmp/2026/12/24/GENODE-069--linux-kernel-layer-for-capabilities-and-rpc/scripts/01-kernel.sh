#!/usr/bin/env bash
# Build a guest kernel for caprpc. Nothing is installed on this machine.
#   01-kernel.sh plain   for measurements
#   01-kernel.sh debug   with KASAN and lockdep, finds mistakes and is slow
# The options are those of sources/caprpc/qemu/kernel.sh, and in addition KVM
# guest support and Binder, which serves as a comparison.
set -euo pipefail
kind=${1:?plain or debug}
ticket=$(realpath "$(dirname "$0")/..")
src=$ticket/sources/local/linux-6.18.71
out=$ticket/sources/local/kernel-$kind
tools=$ticket/sources/local/pahole/usr
export PATH=$tools/bin:$PATH LD_LIBRARY_PATH=$tools/lib/x86_64-linux-gnu
mkdir -p "$out"
kmake() { make -C "$src" O="$out" ARCH=x86_64 "$@"; }
set_options() { "$src/scripts/config" --file "$out/.config" "$@"; }

kmake -s x86_64_defconfig
set_options -d WERROR -d DEBUG_INFO_NONE -d DEBUG_INFO_REDUCED -d DEBUG_INFO_SPLIT \
    -d DEBUG_INFO_DWARF4 -d DEBUG_INFO_DWARF5 -e DEBUG_KERNEL \
    -e DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT -e DEBUG_INFO_BTF \
    -e PERF_EVENTS -e BPF_EVENTS -e FTRACE -e KPROBES -e KPROBE_EVENTS -e UPROBE_EVENTS \
    -e BPF -e BPF_SYSCALL -e BPF_JIT -e BPF_JIT_ALWAYS_ON -e SCHED_CLASS_EXT \
    -e PROC_FS -e SYSFS -e TMPFS -e DEVTMPFS -e BLK_DEV_INITRD -e RD_GZIP \
    -e SERIAL_8250 -e SERIAL_8250_CONSOLE -e UNIX -e FUTEX -e POSIX_TIMERS \
    -e BINFMT_ELF -e SMP -e MODULES -e MODULE_UNLOAD -e HIGH_RES_TIMERS -e ACPI \
    -d SCHED_PROXY_EXEC \
    -e HYPERVISOR_GUEST -e PARAVIRT -e KVM_GUEST \
    -e ANDROID_BINDER_IPC -e ANDROID_BINDERFS --set-str ANDROID_BINDER_DEVICES "" \
    -d DRM -d SOUND -d WLAN -d WIRELESS -d USB_SUPPORT -d NETFILTER -d NFS_FS -d ETHERNET -d MODULE_SIG
[ "$kind" = plain ] || set_options -e KASAN -e KASAN_INLINE -e PROVE_LOCKING -e DEBUG_ATOMIC_SLEEP \
    -e DEBUG_LIST -e SLUB_DEBUG_ON -e DEBUG_KMEMLEAK -e KCOV -d RANDOMIZE_BASE
kmake -s olddefconfig
wanted="BPF_SYSCALL BPF_JIT SCHED_CLASS_EXT DEBUG_INFO_BTF ANDROID_BINDER_IPC ANDROID_BINDERFS KVM_GUEST MODULES MODULE_UNLOAD"
[ "$kind" = plain ] || wanted+=" KASAN PROVE_LOCKING DEBUG_KMEMLEAK"
for key in $wanted; do
    grep -qx "CONFIG_$key=y" "$out/.config" || { echo "CONFIG_$key is missing" >&2; exit 1; }
done
kmake -s -j"${JOBS:-8}" bzImage modules
cp "$out/.config" "$ticket/sources/kernel-$kind.config"
echo "OK $out/arch/x86/boot/bzImage"
