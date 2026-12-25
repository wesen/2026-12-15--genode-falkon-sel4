#!/bin/bash
# Record what the minimal programs ask of the system.
# usage: 04-measure.sh DESKTOP OUT
# DESKTOP is build/blink/linux/desktop of the checkout: Unicode data, packs, fonts.
set -euo pipefail
desktop=$(realpath "${1:?desktop}") here=$(dirname "$(realpath "$0")")
cd "${2:?output directory}"

# Only the files that a window of the desktop has: no fonts of this machine.
# /usr is there for strace, time and the fonts' standard configuration.
box() {
    bwrap --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp \
        --ro-bind "$desktop" /app --ro-bind "$desktop/fonts" /fonts --ro-bind "$desktop/fonts.conf" /etc/fonts/fonts.conf \
        --ro-bind "$here/page.html" /page.html --bind . /out --chdir /out --unshare-all --die-with-parent "$@"
}
command_of() {
    case $1 in
    v8*)           run=(./$1 /app/icudtl.dat) ;;
    blink-minimal) run=(./blink-minimal /app /page.html $1.ppm) ;;
    blink-static|blink-jitless)
        run=(env BLINK_JITLESS=1 ./${1/jitless/minimal} /app /page.html $1.ppm) ;;
    esac
}
names=(v8-minimal v8-static blink-minimal blink-jitless blink-static)
for name in "${names[@]}"; do # one after the other, because of the times
    command_of $name
    echo "## $name"
    for i in 1 2 3; do
        box /usr/bin/time -f '%e s elapsed, %U s user, %S s system, %M KiB resident' "${run[@]}" 2>&1 | grep -v '^==\|^blink' || :
    done
done
for name in "${names[@]}"; do
    command_of $name
    box strace -f -o $name.trace "${run[@]}" > /dev/null 2>&1 &
done
wait
for p in v8-minimal v8-static blink-minimal blink-static; do
    echo "## $p"; size $p; readelf -lW $p | grep -E 'LOAD|TLS|Type'
    nm -D --undefined-only $p 2>/dev/null | awk '{print $NF}' | sed 's/@.*//' | sort -u > $p.imports || :
    echo "$(wc -l < $p.imports) imported functions"
done
