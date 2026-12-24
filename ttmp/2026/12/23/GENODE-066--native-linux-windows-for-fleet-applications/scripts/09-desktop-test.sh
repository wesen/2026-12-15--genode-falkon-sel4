#!/bin/bash
# Run applications under i3 on an invisible screen, use Tasks and measure.
# usage: 09-desktop-test.sh CHECKOUT OUTPUT-DIRECTORY [APPLICATIONS]
set -u
root=$(realpath "$1") out=$(realpath "$2") apps=${3:-tasks}
export DISPLAY=:247 LC_ALL=C.UTF-8
run=$(mktemp -d) # short, for the limit of 107 characters
log=$out/run.log; rm -f "$log"
Xvfb $DISPLAY -screen 0 1600x1000x24 >/dev/null 2>&1 & x=$!
sleep 0.7
cat >"$out/i3.config" <<END
# i3 config file (v4)
font pango:monospace 9
ipc-socket $run/i3.sock
default_border normal
END
i3 -c "$out/i3.config" >/dev/null 2>&1 & i=$!
sleep 0.5
start=$(date +%s%3N)
node "$root/repos/gems/experiments/host/native.mjs" ${ENGINE:+--engine "$ENGINE"} --demo --apps "$apps" >>"$log" 2>&1 & n=$!
count=$(tr , '\n' <<<"$apps" | grep -vc '^indexer$') # it has no window
for ((k = 0; k < 200; k++)); do [[ $(grep -c 'PRESENT frame=1 ' "$log") -ge $count ]] && break; sleep 0.05; done
echo "first frames after $(($(date +%s%3N) - start)) ms, including the build of the packages"
sleep 3
import -window root "$out/start.png"
w=$(xdotool search --classname fleet-tasks | tail -1)
xdotool windowfocus --sync "$w"
# Window coordinates, because i3 adds a title bar around the window.
xdotool mousemove --window "$w" 160 78 click 1; sleep 0.3
xdotool type --delay 30 "Written in our own Blink"; xdotool key Return; sleep 1
import -window root "$out/typed.png"
for p in $(pgrep -x blink_app); do
    awk -v p="$p" '/^Rss|^Pss:|^Private_Dirty/ {printf "%s %.1f MiB  ", $1, $2 / 1024} END {print "process", p}' /proc/$p/smaps_rollup
done
c() { awk '{print $14 + $15}' /proc/$1/stat; }
p=$(pgrep -x blink_app | head -1); a=$(c $p); sleep 5; b=$(c $p); echo "processor time while idle: $(((b - a) * 10)) ms in 5 s"
kill -TERM $n; wait $n; echo "exit $?"; sleep 0.3; echo "processes left: $(pgrep -xc 'blink_app|display')"
kill $i $x; rm -r "${run:?}"
grep PRESENT "$log" | tail -12
