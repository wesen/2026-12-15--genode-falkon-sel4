#!/bin/bash
# Applications under i3 on an invisible screen: memory, typing, closing, a crash, the end.
# usage: [FLEET_STRICT=1] 04-window-test.sh CHECKOUT OUTPUT-DIRECTORY
set -u
root=$(realpath "$1") out=$(realpath "$2") screen=${SCREEN:-251}
export DISPLAY=:$screen LC_ALL=C.UTF-8
run=$(mktemp -d); log=$out/run.log; rm -f "$log"
Xvfb $DISPLAY -screen 0 1600x1000x24 >/dev/null 2>&1 & x=$!
until xdpyinfo >/dev/null 2>&1; do sleep 0.05; done
printf '# i3 config file (v4)\nfont pango:monospace 9\nipc-socket %s/i3.sock\n' "$run" >"$out/i3.config"
i3 -c "$out/i3.config" >/dev/null 2>&1 & i=$!
sleep 0.5
start=$(date +%s%3N)
node "$root/repos/gems/experiments/host/native.mjs" --demo --apps tasks,files,monitor,notebook,indexer >>"$log" 2>&1 & n=$!
until (($(grep -c 'PRESENT frame=1 ' "$log") >= 4)); do sleep 0.05; kill -0 $n || { cat "$log"; exit 1; }; done
echo "four windows after $(($(date +%s%3N) - start)) ms"
sleep 2.5
group=$(sed 's/^0:://' /proc/$n/cgroup); group=/sys/fs/cgroup${group%/host}
mib() { awk '/^(anon|shmem|kernel) / {s += $2} END {printf "%.1f MiB", s / 1048576}' "$1/memory.stat"; }
for g in "$group"/*/; do echo "  $(basename "$g"): $(mib "$g") of $(awk '{print $1 == "max" ? "any" : $1 / 1048576}' "$g/memory.max"), $(wc -l <"$g/cgroup.procs") processes, filter $(for p in $(cat "$g/cgroup.procs"); do awk '/^Seccomp:/ {printf $2}' /proc/$p/status; done)"; done
window() { xdotool search --onlyvisible --classname "fleet-$1" 2>/dev/null | tail -1; }
import -window "$(window monitor)" "$out/monitor.png"
w=$(window tasks); xdotool windowfocus --sync "$w"; xdotool mousemove --window "$w" 160 78 click 1; sleep 0.2
xdotool type --delay 15 "Written with a worker of its own"; xdotool key Return; sleep 0.7
import -window "$w" "$out/typed.png"
xdotool key ctrl+q; sleep 1.2
echo "after Ctrl+Q in Tasks: window $(window tasks | wc -l), groups $(ls -d "$group"/tasks* 2>/dev/null | wc -l)"
i3-msg -s "$run/i3.sock" "[id=$(window files)] kill" >/dev/null; sleep 1.2
echo "after closing Files with i3: window $(window files | wc -l), groups $(ls -d "$group"/files* 2>/dev/null | wc -l)"
crash() { for p in $(cat "$group"/notebook_ui.*/cgroup.procs); do [[ $(cat /proc/$p/comm) = blink_app ]] && kill -SEGV "$p"; done; sleep 1.8; }
crash; echo "after a crash of Notebook: window $(window notebook | wc -l)"
crash; echo "after a second crash: window $(window notebook | wc -l)"
xdotool windowfocus --sync "$(window monitor)"; xdotool key ctrl+q
for ((k = 0; k < 60; k++)); do kill -0 $n 2>/dev/null || break; sleep 0.05; done
kill -0 $n 2>/dev/null && { echo "still running after the last window"; kill $n; }; wait $n; echo "exit $?"
sleep 0.3; echo "left: $(pgrep -c 'blink_app|fleet_|display$') processes, $([[ -d $group ]] && echo the group || echo no group), $(ls -d /tmp/fleet-?????? 2>/dev/null | wc -l) folders"
kill $i $x; rm -r "${run:?}"
grep -iE "refused|forbidden|denied|error|limits" "$log" | sort | uniq -c | head
