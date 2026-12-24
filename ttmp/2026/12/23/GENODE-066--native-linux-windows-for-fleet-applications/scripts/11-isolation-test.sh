#!/bin/bash
# Look at the running windows from outside, end one by force and close another.
# usage: 11-isolation-test.sh CHECKOUT LOG
root=$(realpath "$1") log=$2; : >"$log"
export DISPLAY=:249 LC_ALL=C.UTF-8
Xvfb $DISPLAY -screen 0 1600x1000x24 >/dev/null 2>&1 & x=$!; sleep 0.7
start=$(date +%s%3N)
node "$root/repos/gems/experiments/host/native.mjs" --demo --apps tasks,files,notebook,indexer,monitor,console >>"$log" 2>&1 & n=$!
for ((k = 0; k < 200; k++)); do [[ $(grep -c 'PRESENT frame=1 ' "$log") -ge 5 ]] && break; sleep 0.05; done
echo "five windows after $(($(date +%s%3N) - start)) ms, including the build of the packages"; sleep 2
echo "windows: $(xdotool search --class Fleet | wc -l), blink_app: $(pgrep -xc blink_app)"
p=$(pgrep -x blink_app | head -1)
for s in net pid mnt user ipc; do [[ $(readlink /proc/$p/ns/$s) != "$(readlink /proc/self/ns/$s)" ]] && echo -n "own $s; " || echo -n "SHARED $s; "; done; echo
echo "network interfaces: $(tail -n +3 /proc/$p/net/dev | cut -d: -f1 | xargs)"
echo "files it can reach: $(ls /proc/$p/root 2>&1 | xargs)"
echo "open: $(ls -l /proc/$p/fd 2>&1 | awk '{print $NF}' | sed 's/:.*//' | sort | uniq -c | xargs)"
echo "privileges: $(grep -E 'CapEff|NoNewPrivs|Seccomp:' /proc/$p/status | xargs)"
# bwrap's arguments name the application, blink_app is its descendant.
outer=$(pgrep -f '^bwrap --bind [^ ]*/tasks-' | head -1)
inner=$(pstree -p "$outer" | grep -o 'blink_app([0-9]*' | head -1 | tr -dc 0-9)
others() { pgrep -x blink_app | grep -vx "$inner" | sort | xargs; }
before=$(others); frames=$(grep -c 'PRESENT frame=1 ' "$log")
echo "Tasks is process $inner, the others are $before"; kill -SEGV "$inner"; sleep 1.5
[[ -e /proc/$inner ]] && echo "still there" || echo "Tasks has crashed"
echo "now: $(pgrep -x blink_app | sort | xargs)"
echo "new first frames: $(($(grep -c 'PRESENT frame=1 ' "$log") - frames)), windows $(xdotool search --class Fleet | wc -l)"
kill -TERM $n; wait $n; echo "exit $?"; sleep 0.3; echo "left: $(pgrep -xc 'blink_app|display')"; kill $x
