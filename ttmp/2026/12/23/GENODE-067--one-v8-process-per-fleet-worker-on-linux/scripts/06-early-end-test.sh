#!/bin/bash
# The launcher has to end when a window fails at once, and when there is no display.
# usage: 06-early-end-test.sh CHECKOUT DIRECTORY
root=$(realpath "$1") d=$(realpath "$2")/early; mkdir -p "$d/fonts"
cp "$root"/build/blink/linux/desktop/{display,fleet_worker,fleet_records,icudtl.dat} "$d/"
for f in blink_resources.pak blink_strings_en-US.pak fonts.conf; do echo x >"$d/$f"; done
echo 'int main(){return 1;}' | gcc -x c - -o "$d/blink_app"
Xvfb :258 -screen 0 800x600x24 >/dev/null 2>&1 & x=$!; sleep 0.6
folders() { find /tmp -maxdepth 1 -name 'fleet-*' | sort; }
before=$(folders)
for screen in :258 :257; do
    DISPLAY=$screen timeout -k 2 12 node "$root/repos/gems/experiments/host/native.mjs" --engine "$d" --demo --apps tasks,files >"$d/log$screen" 2>&1
    echo "screen $screen: exit $? (124 or 137: it had to be stopped)"; grep -iE "error|display:" "$d/log$screen" | head -4
done
[[ $(folders) = "$before" ]] && echo 'no folder left in /tmp' || echo 'A FOLDER IS LEFT IN /tmp'
kill $x
