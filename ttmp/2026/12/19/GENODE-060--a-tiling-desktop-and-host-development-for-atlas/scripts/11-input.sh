#!/bin/bash
# Check sizes, wheel, clipboard, buttons and modifiers in a guest filled by 07-fill.mjs.
# Compares what the applications stored and takes frames for the rest.
# usage, from the Genode checkout: 11-input.sh RUN
G=$1
here=$(dirname "$(realpath "$0")")
source "$here/04-guest.sh"
log=$(realpath "$here/../sources/local")/$G.serial
mouse() { python3 -B "$here/05-mouse.py" "$G" "$@" >/dev/null; }
key() { local a=(); for k in "$@"; do a+=("sendkey $k" wait:0.25); done; hmp "${a[@]}" >/dev/null; }
check() { if [[ $2 == *"$3"* ]]; then echo "PASS $1"; else echo "FAIL $1: $2"; fi; }
text() { hmp "text:$1" >/dev/null; }
frame() { shot "$1" >/dev/null; }
read_file() { op call files read '"input.txt"'; }
hmp 'sendkey f12' wait:1 >/dev/null
sizes=$(grep -a 'blink resized' "$log" | sed 's/.*resized //' | sort -u | tr '\n' ' ')
check "windows resized ($sizes)" "$sizes" "x"
frame i1
# The tiles of 07-fill: Sketch | Tasks over Monitor | Notebook over Files
mouse 1700,185; key ctrl-a ctrl-c
mouse 1825,600; text input; key ret
text abc; hmp 'sendkey left 900' wait:1.3 >/dev/null; text X; key end ret
text one; key shift-meta_l-l; text two; key ret
key ctrl-v; hmp wait:1.5 >/dev/null
got=$(read_file)
check "a held arrow moves the cursor" "$got" 'Xabc\n'
check "Shift before Super types nothing" "$got" '\nonetwo\n'
check "copy in Notebook, paste in Files" "$got" 'Goldberg, Smalltalk-80\n'
key ctrl-z; hmp wait:1.5 >/dev/null
got=$(read_file); [[ $got != *Goldberg* ]] && echo "PASS Ctrl+Z" || echo "FAIL Ctrl+Z: $got"
key ctrl-shift-z; hmp wait:1.5 >/dev/null
check "Ctrl+Shift+Z" "$(read_file)" Goldberg
frame i2
focus() { grep -a 'DESK frame' "$log" | tail -1 | sed 's/.* \(focus=[0-9]*\) .*/\1/'; }
id() { grep -a "DESK registered fleet -> $1_ui" "$log" | tail -1 | sed 's/.* id=\([0-9]*\) .*/focus=\1/'; }
mouse right:800,195; hmp wait:0.4 >/dev/null; frame i3
check "a right click moves the focus" "$(focus)" "$(id tasks)"
key ret; hmp wait:0.5 >/dev/null; frame i5
mouse 1825,900
check "a click moves it back" "$(focus)" "$(id files)"
key meta_l-shift-left; hmp wait:0.8 >/dev/null; frame i4
grep -aE 'DESK refused|rror' "$log" | grep -avE 'unknown fd|fcntl|Fleet error' | tail -3
