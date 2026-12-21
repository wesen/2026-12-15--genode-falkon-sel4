#!/bin/bash
# Capture the inputs that the finished desktop and its launcher actually use.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
a=$here/../sources
app=depot/lab/bin/x86_64/blink_window/local/blink_window
b=repos/gems/experiments/blink
raw=depot/lab/raw
test -s build/blink/window.map
if grep -Eq '\b__wrap_m(un)?map\b' build/blink/window.map;then
    echo 'Unexpected diagnostic mapping wrapper' >&2;exit 1
fi
{
    git rev-parse HEAD
    file build/blink/out/obj/third_party/blink/genode/libdocument.a
    cat build/blink/out/window.profile build/blink/pack_sizes.h
    python3 -B "$b/../verify-layout.py" depot/lab/bin/x86_64/js_service/local/js_service worker
    readelf -WlS depot/lab/bin/x86_64/js_service/local/js_service |grep -E '^[[:space:]]+LOAD |\] \.(eh_frame|gcc_except_table) ' |sed 's/ *$//'
    python3 -B "$b/../verify-layout.py" "$app" desktop
    echo 'No direct mmap or munmap wrapper symbol in the link map'
    stat -c '%n %s' "$app" "$raw"/fleet/local/{index.html,studio.js,*libc.lib.so} "$raw"/blink_window/local/*.pak
    readelf -Wd "$app" |grep NEEDED
    readelf -WlS "$app" | grep -E '^[[:space:]]+LOAD |\] \.(blink_fixed|eh_frame|gcc_except_table|data|bss|ff_tables) ' | sed 's/ *$//'
    grep -m1 '^config' "$raw/fleet/local/notes.config"
    sha256sum "$app" "$raw"/{fleet/local/{index.html,studio.js,*libc.lib.so},desktop_shell/local/index.html,blink_window/local/*.pak}
    sha256sum depot/lab/bin/x86_64/{js_service/local/js_service,records/local/records,studio_serial/local/pc_uart,html_wm/local/wm,sketch/local/sketch}
    (cd "$a/local";sha256sum desktop.img)
} > "$a/build.txt"
cp "$a/local/desktop.img.sha256" "$a/image.sha256"
sha256sum -c --quiet "$a/image.sha256"
wc -l "$a/image.sha256"
