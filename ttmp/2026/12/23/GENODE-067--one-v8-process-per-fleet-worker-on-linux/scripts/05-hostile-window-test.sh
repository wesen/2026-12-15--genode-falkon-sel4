#!/bin/bash
# The hostile windows of GENODE-066 against the new window program, all at the same time.
# usage: 05-hostile-window-test.sh CHECKOUT DIRECTORY
# Open one quiet window beside each hostile one, and type into the quiet one meanwhile.
here=$(realpath "$(dirname "$(realpath "$0")")"/../../GENODE-066*/scripts) code=$(realpath "$1")/repos/gems/experiments/blink/linux d=$(realpath "$2")
g++ -std=gnu++20 -O2 -static -I"$code" "$here/12-hostile.cc" -o "$d/app" || exit 1
make -s -C "$code" OUT="$d" "$d/display" || exit 1
number=260
attack() {
    role=$1 d=$d/run-$1; mkdir -p "$d"; export DISPLAY=:$2 LC_ALL=C.UTF-8
    Xvfb $DISPLAY -screen 0 1000x400x24 >/dev/null 2>&1 & x=$!; sleep 0.8
    echo "== $role"
    echo -n quiet >"$d/quiet"; echo -n $role >"$d/$role"; mkfifo "$d/in"
    "$d/../display" bwrap --unshare-all --die-with-parent --clearenv --dev /dev --proc /proc --ro-bind "$d/../app" /app /app \
        <"$d/in" >"$d/out" 2>"$d/err" & p=$!
    exec 9>"$d/in"; rm "$d/in"
    printf 'open 1 quiet 300 300 - %s Quiet\nopen 2 %s 300 300 - %s Hostile\n' "$d/quiet" $role "$d/$role" >&9
    sleep 0.8; w=$(xdotool search --classname fleet-quiet | tail -1); xdotool windowfocus "$w"; echo -n secret | xclip -selection clipboard 9>&- >/dev/null
    sleep 0.7
    for ((k = 0; k < 10; k++)); do xdotool key a; sleep 0.1; done
    echo "keys that arrived within the second: $(grep -c 'quiet: key' "$d/err") of 10"
    [[ $role = deaf ]] && { h=$(xdotool search --classname fleet-deaf | tail -1); xdotool windowfocus "$h"; xdotool mousemove 10 10; for ((k = 0; k < 40; k++)); do xdotool type --delay 0 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa; done
        xdotool windowfocus "$w"; n=$(grep -c 'quiet: key' "$d/err"); xdotool key b; sleep 0.2; echo "after 1600 unread keys, the quiet window got $(($(grep -c 'quiet: key' "$d/err") - n)) of 1"; }
    echo "clipboard: $(timeout 2 xclip -o -selection clipboard -t UTF8_STRING)"
    kill -0 $p 2>/dev/null && echo "display is running" || echo "DISPLAY HAS ENDED"
    grep -v 'quiet: key' "$d/err" | sort | uniq -c | head -8
    exec 9>&-; timeout 5 tail --pid=$p -f /dev/null || { echo "display does not end"; kill -9 $p; }
    echo "reported: $(sort "$d/out" | xargs)"
    kill $x
}
for role in shrink bogus short deaf flood; do attack $role $number >"$d/$role.txt" 2>&1 & number=$((number + 1)); done; wait
cat "$d"/*.txt
