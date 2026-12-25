#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
if [[ $# != 2 || ! -f "$1/scripts/config" ]]; then
    echo "Usage: make kernel LINUX=/absolute/path/to/linux-6.18.x" >&2
    exit 2
fi
src=$(realpath "$1")
mkdir -p "$2"
out=$(realpath "$2")
version=$(make -s -C "$src" kernelversion)
case "$version" in 6.18|6.18.*) ;; *) echo "Need Linux 6.18.x, got $version"; exit 2;; esac
kmake() { make -C "$src" O="$out" ARCH=x86_64 "$@"; }
kmake x86_64_defconfig
cfg="$out/.config"
"$src/scripts/config" --file "$cfg" \
    -d WERROR -d DEBUG_INFO_NONE -d DEBUG_INFO_REDUCED -d DEBUG_INFO_SPLIT \
    -d DEBUG_INFO_DWARF4 -d DEBUG_INFO_DWARF5 -e DEBUG_KERNEL \
    -e DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT -e DEBUG_INFO_BTF \
    -e PERF_EVENTS -e BPF_EVENTS -e FTRACE -e KPROBES -e KPROBE_EVENTS -e UPROBE_EVENTS -e BPF -e BPF_SYSCALL -e BPF_JIT -e BPF_JIT_ALWAYS_ON -e SCHED_CLASS_EXT \
    -e PROC_FS -e SYSFS -e TMPFS -e DEVTMPFS -e BLK_DEV_INITRD -e RD_GZIP \
    -e SERIAL_8250 -e SERIAL_8250_CONSOLE -e UNIX -e FUTEX -e POSIX_TIMERS \
    -e BINFMT_ELF -e SMP -e MODULES -e HIGH_RES_TIMERS -e ACPI \
    -d SCHED_PROXY_EXEC
kmake olddefconfig
for key in BPF_EVENTS BPF_SYSCALL BPF_JIT SCHED_CLASS_EXT DEBUG_INFO_BTF SYSFS PROC_FS \
           DEVTMPFS BLK_DEV_INITRD RD_GZIP SERIAL_8250_CONSOLE UNIX FUTEX BINFMT_ELF SMP; do
    grep -qx "CONFIG_$key=y" "$cfg" || {
        echo "Missing CONFIG_$key. Check pahole, compiler and Kconfig dependencies." >&2
        exit 1
    }
done
kmake -j"${JOBS:-4}" bzImage
echo "$out/arch/x86/boot/bzImage"
