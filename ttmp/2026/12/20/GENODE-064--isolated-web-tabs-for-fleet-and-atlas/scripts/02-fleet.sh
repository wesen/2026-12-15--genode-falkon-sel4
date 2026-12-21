#!/bin/bash
# Recover verified Fleet outputs only, including scripts built with the Slop documents.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
from=$(realpath "$1")
previous=$(echo "$s"/../../GENODE-063--*/sources)
image=$previous/local/desktop.img
test "$from" != "$PWD"
(cd "$(dirname "$image")";tail -1 "$previous/build.txt" | sha256sum --check)
mkdir -p build/boot build/retained
cp -a "$from"/build/boot/disk build/boot/
part=$(sgdisk -i 3 "$image")
start=$(awk '/First sector:/ {print $3}' <<<"$part")
length=$(awk '/Partition size:/ {print $3}' <<<"$part")
dd if="$image" of=build/retained/volume bs=1M iflag=skip_bytes,count_bytes \
    skip=$((512*start)) count=$((512*length)) conv=sparse status=none
debugfs -R "rdump /depot build/retained" build/retained/volume
(cd build/retained;sha256sum -c --quiet "$previous/image.sha256";grep -E '^[a-f0-9]{64}  depot/' "$previous/build.txt"|sha256sum -c --quiet)
for name in bin raw pkg;do
    cp -a "build/retained/depot/lab/$name" depot/lab/
done
for item in blink_window:blink records:services js_service:js_services;do
    folder=depot/lab/src/${item%:*}
    mkdir -p "$folder"
    test -e "$folder/local" || ln -s "$PWD/repos/gems/experiments/${item#*:}" "$folder/local"
done
cp -a "$from/depot/lab/src/studio_serial" depot/lab/src/
mkdir -p depot/lab/src/sketch
ln -s "$PWD/repos/gems/experiments/desktop_shell/sketch" depot/lab/src/sketch/local
cp -a "$from/depot/lab/src/html_wm" depot/lab/src/
for kind in desktop_shell/ui workspace;do
    (cd "repos/gems/experiments/$kind";pnpm install --frozen-lockfile --offline)
done
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
if [[ ! -f build/hw/Makefile ]];then tool/create_builddir x86_64 BUILD_DIR="$PWD/build/hw";fi
sed "s#$from#$PWD#g;s/MAKE += -j4/MAKE += -j2/" "$from/build/hw/etc/build.conf" >build/hw/etc/build.conf
cat depot/lab/pkg/fleet/local/runtime
