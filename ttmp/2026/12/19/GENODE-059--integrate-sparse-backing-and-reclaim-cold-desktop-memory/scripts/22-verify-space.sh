#!/bin/bash
# Run from sculpt-lab/source after cleanup. No VM is booted.
set -euo pipefail
root=$(realpath "$(dirname "$0")/../../../../../..")
for p in ../try-web ../try-notes ../try-atlas ../run-falkon.sh;do test -x "$p";bash -n "$p";done
for p in ../{atlas-hw,notes-hw,desk-budget,desk-hw,desk-observed,sculpt-falkon-hw,sculpt-falkon-sel4,atlas-usb-uefi}.img;do
    test -s "$p"
    qemu-img info -f raw "$p" >/dev/null
done
for p in ../desk-grow14.qcow2 "$root"/ttmp/2026/12/19/GENODE-{042,049,055}--*/sources/local/*desktop.qcow2; do
   qemu-img info --backing-chain "$p" |grep '^image:'
   qemu-img check "$p"
done
test -s depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a/libQt6WebEngineCore.lib.so
test -s depot/lab/bin/x86_64/blink_window/local/blink_window
test -s depot/lab/bin/x86_64/js_service/local/js_service
git status -sb
df -B1 /
du -xs -B1 .. "$root"
du -xh -d1 . |sort -hr |head -8
df -h /
