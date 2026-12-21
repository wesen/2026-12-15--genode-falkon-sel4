#!/bin/bash
# Import only the unchanged guest programs and base-hw boot inputs. Never copy a disk.
# From the new worktree: bash 04-bootstrap.sh /path/to/prepared-genode
set -euo pipefail
from=$(realpath "$1")
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
mkdir -p build/boot depot/lab/{bin/x86_64,raw,pkg}
cp -a "$from/build/boot/disk" build/boot/
for name in js_service records sketch studio_serial; do
    mkdir -p "depot/lab/bin/x86_64/$name"
    cp -a "$from/depot/lab/bin/x86_64/$name/local" "depot/lab/bin/x86_64/$name/"
    if [[ -f "$from/depot/lab/bin/x86_64/$name/local.hash" ]]; then
        cp "$from/depot/lab/bin/x86_64/$name/local.hash" "depot/lab/bin/x86_64/$name/"
    fi
    sha256sum "depot/lab/bin/x86_64/$name/local/"*
done
cp -a "$from"/depot/lab/pkg/{records,studio_serial} depot/lab/pkg/
cp -a "$from"/depot/lab/raw/{js_service,records} depot/lab/raw/
for pair in records:services js_service:js_services blink_window:blink;do
    root=depot/lab/src/${pair%:*}
    mkdir -p "$root"
    test -e "$root/local" || ln -s "$PWD/repos/gems/experiments/${pair#*:}" "$root/local"
done
cp -a "$from/depot/lab/src/studio_serial" depot/lab/src/
if [[ ! -e build/hw/Makefile ]];then tool/create_builddir x86_64 BUILD_DIR="$PWD/build/hw";fi
sed "s#$from#$PWD#g;s/MAKE += -j4/MAKE += -j2/" "$from/build/hw/etc/build.conf" >build/hw/etc/build.conf
nice make -C build/hw server/wm KERNEL=hw BOARD=pc \
    CROSS_DEV_PREFIX="$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
mkdir -p depot/lab/bin/x86_64/html_wm/local
cp -L build/hw/bin/wm depot/lab/bin/x86_64/html_wm/local/
sha256sum depot/lab/bin/x86_64/html_wm/local/wm
