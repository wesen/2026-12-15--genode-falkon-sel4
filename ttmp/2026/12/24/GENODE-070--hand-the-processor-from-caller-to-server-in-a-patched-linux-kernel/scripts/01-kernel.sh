#!/usr/bin/env bash
# Build the guest kernels of GENODE-069 again, with sources/kernel-patches applied.
#   01-kernel.sh          here, about 25 minutes
#   01-kernel.sh HOST     on a computer that ssh reaches, and fetch the result
# HOST needs flex bison libelf-dev libssl-dev bc dwarves and GCC 12. Nothing is installed.
set -euo pipefail
host=${1:-}
ticket=$(realpath "$(dirname "$0")/..")
base=$(realpath "$ticket"/../GENODE-069--*)
local=$ticket/sources/local
version=linux-6.18.71
mkdir -p "$local"
# The source is needed here in any case, to build modules.
rm -rf "${local:?}/$version"
cp -al "$base/sources/local/$version" "$local/$version" # hard links. patch replaces files
for p in "$ticket"/sources/kernel-patches/*.patch; do patch -s -p1 -d "$local/$version" < "$p"; done

build='
set -euo pipefail
cd "$1"
for kind in plain debug; do
    (
        mkdir -p kernel-$kind
        cp kernel-$kind.config kernel-$kind/.config
        make -s -C '$version' O="$PWD/kernel-$kind" CC=gcc-12 HOSTCC=gcc-12 olddefconfig
        nice make -s -C '$version' O="$PWD/kernel-$kind" CC=gcc-12 HOSTCC=gcc-12 -j"$2" bzImage modules
    ) > kernel-$kind.log 2>&1 &
    pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || failed=1; done
tail -n 3 kernel-*.log
exit ${failed:-0}'

if [ -z "$host" ]; then
    cp "$base"/sources/kernel-{plain,debug}.config "$local/"
    tools=$base/sources/local/pahole/usr
    PATH=$tools/bin:$PATH LD_LIBRARY_PATH=$tools/lib/x86_64-linux-gnu bash -c "$build" - "$local" 4
else
    there=genode-070
    ssh "$host" "mkdir -p $there && rm -rf ./$there/$version"
    rsync -a "$base"/sources/kernel-{plain,debug}.config "$base/sources/local/$version.tar.xz" "$ticket/sources/kernel-patches" "$host:$there/"
    ssh "$host" "cd $there && tar xf $version.tar.xz && for p in kernel-patches/*.patch; do patch -s -p1 -d $version < \$p; done"
    ssh "$host" bash -s - "$there" 20 <<< "$build"
    # What a guest and the build of a module need
    rsync -a --prune-empty-dirs --include='scripts/***' --include='tools/***' --exclude='*.o' --exclude='*.a' --exclude='.*.cmd' \
        --exclude='vmlinux.unstripped' --exclude='.tmp_vmlinux*' "$host:$there/kernel-plain" "$host:$there/kernel-debug" "$local/"
    home=$(ssh "$host" pwd)
    for kind in plain debug; do
        sed -i "s|$home/$there|$local|g" "$local/kernel-$kind/Makefile"
        ln -sfn "$local/$version" "$local/kernel-$kind/source"
    done
fi
for kind in plain debug; do
    for key in KASAN PROVE_LOCKING DEBUG_KMEMLEAK DEBUG_INFO_BTF SCHED_CLASS_EXT KVM_GUEST MODULE_UNLOAD ANDROID_BINDER_IPC; do
        cmp -s <(grep -w "CONFIG_$key" "$base/sources/kernel-$kind.config") <(grep -w "CONFIG_$key" "$local/kernel-$kind/.config") || echo "CONFIG_$key differs in $kind" >&2
    done
    ls -la "$local/kernel-$kind/arch/x86/boot/bzImage"
done
