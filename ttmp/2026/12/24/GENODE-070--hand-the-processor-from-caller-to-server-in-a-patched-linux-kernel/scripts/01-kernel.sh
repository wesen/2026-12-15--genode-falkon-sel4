#!/usr/bin/env bash
# Build the guest kernel of GENODE-069 again, with sources/kernel-patches applied.
#   01-kernel.sh plain   for measurements
#   01-kernel.sh debug   with KASAN and lockdep
# Same source and options as there. Nothing is installed on this machine.
set -euo pipefail
kind=${1:?plain or debug}
ticket=$(realpath "$(dirname "$0")/..")
base=$(realpath "$ticket"/../GENODE-069--*)
src=$ticket/sources/local/linux-6.18.71
out=$ticket/sources/local/kernel-$kind
tools=$base/sources/local/pahole/usr
export PATH=$tools/bin:$PATH LD_LIBRARY_PATH=$tools/lib/x86_64-linux-gnu
if [ ! -d "$src" ]; then # hard links. patch replaces a file and leaves the original alone
    cp -al "$base/sources/local/linux-6.18.71" "$src.new"
    for p in "$ticket"/sources/kernel-patches/*.patch; do patch -s -p1 -d "$src.new" < "$p"; done
    mv "$src.new" "$src"
fi
mkdir -p "$out"
cp "$base/sources/kernel-$kind.config" "$out/.config"
make -s -C "$src" O="$out" ARCH=x86_64 olddefconfig
diff <(grep = "$base/sources/kernel-$kind.config") <(grep = "$out/.config") || { echo "the options differ" >&2; exit 1; }
nice make -s -C "$src" O="$out" ARCH=x86_64 -j"${JOBS:-7}" bzImage modules
echo "OK $out/arch/x86/boot/bzImage"
