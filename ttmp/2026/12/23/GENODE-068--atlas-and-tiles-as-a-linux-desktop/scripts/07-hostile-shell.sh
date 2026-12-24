#!/bin/bash
# Hostile shells, and an application that acts as a shell. All roles at the same time.
# usage: 07-hostile-shell.sh CHECKOUT DIRECTORY
here=$(dirname "$(realpath "$0")"); mkdir -p "$2"; d=$(realpath "$2") code=$(realpath "$1")/repos/gems/experiments/blink/linux
g++ -std=gnu++20 -O2 -static -I"$code" "$here/07-hostile-shell.cc" -o "$d/app" || exit 1
make -s -C "$code" OUT="$d" "$d/display" || exit 1
attack() {
    role=$1 top=$d d=$d/run-$1; rm -rf "${d:?}"; mkdir -p "$d"; export DISPLAY=:$2 LC_ALL=C.UTF-8
    Xvfb $DISPLAY -screen 0 800x400x24 >/dev/null 2>&1 & x=$!; until xdpyinfo >/dev/null 2>&1; do sleep 0.05; done
    app=quiet shell=$role; [[ $role = intruder ]] && app=intruder shell=good
    for r in quiet $app $shell; do echo -n $r >"$d/$r"; done; mkfifo "$d/in"
    "$top/display" --desktop 800x400 bwrap --unshare-all --die-with-parent --clearenv --dev /dev --proc /proc --ro-bind "$top/app" /app /app \
        <"$d/in" >"$d/out" 2>"$d/err" & p=$!
    exec 9>"$d/in"; rm "$d/in"; echo "== $role"
    printf 'shell - %s\nopen 1 quiet 300 300 - %s Quiet\n' "$d/$shell" "$d/quiet" >&9; sleep 0.2
    [[ $role = intruder ]] && printf 'open 2 intruder 300 300 - %s Intruder\n' "$d/intruder" >&9
    sleep 0.5; xdotool windowfocus "$(xdotool search --classname fleet-desktop | tail -1)"; echo -n secret | xclip -selection clipboard 9>&- >/dev/null
    sleep 0.8; for ((k = 0; k < 10; k++)); do xdotool key a; sleep 0.1; done; sleep 0.3
    echo "keys: $(grep -c 'quiet: key' "$d/err") of 10"
    [[ $role = flood ]] && sleep 4.5
    if [[ $role = deaf ]]; then   # keys with Alt go to the shell, and so does the pointer beside the window
        for ((k = 0; k < 40; k++)); do xdotool mousemove $((k % 40)) $k; xdotool key --delay 0 $(printf 'alt+a %.0s' {1..60}); done
        old=$(grep -c 'quiet: key' "$d/err"); xdotool key b; sleep 0.3; echo "after 4800 unread messages: $(($(grep -c 'quiet: key' "$d/err") - old)) of 1 key"
    fi
    echo "pixel in the quiet window: $(import -window root -crop 1x1+200+200 -depth 8 txt:- | grep -o '#[0-9A-F]\{6\}' | head -1), left of it: $(import -window root -crop 1x1+20+200 -depth 8 txt:- | grep -o '#[0-9A-F]\{6\}' | head -1)"
    echo "clipboard: $(timeout 2 xclip -o -selection clipboard -t UTF8_STRING)"
    kill -0 $p 2>/dev/null && echo "display is running, memory $(awk '/VmHWM/ {print int($2 / 1024)}' /proc/$p/status) MiB at most" || echo "DISPLAY HAS ENDED"
    grep -v 'quiet: key' "$d/err" | sort | uniq -c | sort -rn | head -12
    exec 9>&-; timeout 5 tail --pid=$p -f /dev/null || { echo "display does not end"; kill -9 $p; }
    echo "reported: $(sort "$d/out" | xargs)"; kill $x
}
number=280
roles=(${ROLES:-good scenes commands flood deaf big gone intruder})
for role in ${roles[*]}; do attack $role $number >"$d/$role.txt" 2>&1 & number=$((number + 1)); done; wait
for role in ${roles[*]}; do grep -v "X connection" "$d/$role.txt"; done
