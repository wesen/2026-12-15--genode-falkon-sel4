#!/usr/bin/env bash
# Copy the QEMU of this computer with its libraries to ~/genode-070/qemu on HOST, for ON=HOST 03-guest.sh.
# Nothing is installed there. HOST needs a usable /dev/kvm.
#   07-lend-qemu.sh HOST
set -euo pipefail
host=${1:?host}
ticket=$(realpath "$(dirname "$0")/..")
dir=$ticket/sources/local/qemu
rm -rf "${dir:?}"; mkdir -p "$dir"/{lib,bios}
qemu=$(command -v qemu-system-x86_64)
cp -L "$qemu" "$dir/qemu"
ldd "$qemu" | grep -oE '/[^ ]+' | sort -u | xargs -I{} cp -L {} "$dir/lib/"
for f in bios-256k.bin linuxboot_dma.bin kvmvapic.bin; do
    cp -L "$(find -L /usr/share/seabios /usr/share/qemu -name $f -print -quit 2>/dev/null)" "$dir/bios/"
done
cat > "$dir/run" <<'RUN'
#!/bin/sh
d=$(dirname "$(realpath "$0")")
exec "$d/lib/ld-linux-x86-64.so.2" --library-path "$d/lib" "$d/qemu" -L "$d/bios" "$@"
RUN
chmod +x "$dir/run"
rsync -a --delete "$dir" "$host:genode-070/"
ssh "$host" 'genode-070/qemu/run --version | head -1; test -w /dev/kvm && echo "kvm is usable"; lscpu -e=CPU,CORE,CACHE | sed -n 1,10p'
