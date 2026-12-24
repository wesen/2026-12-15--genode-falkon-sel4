#!/bin/bash
# usage: 13-measure.sh CHECKOUT DIRECTORY start|draw
# start: time until the first frames, five runs each. draw: drawing times in three window sizes.
root=$(realpath "$1") d=$(realpath "$2") log=$d/measure.log
export DISPLAY=:25$([[ $3 = start ]] && echo 2 || echo 3) LC_ALL=C.UTF-8 BLINK_FRAMES=1
Xvfb $DISPLAY -screen 0 3840x2160x24 >/dev/null 2>&1 & x=$!; sleep 0.7
launch() { : >"$log"; begin=$(date +%s%3N); node "$root/repos/gems/experiments/host/native.mjs" --demo --apps "$1" >"$log" 2>&1 & n=$!; }
frames() { for ((k = 0; k < 400; k++)); do [[ $(grep -c 'PRESENT frame=1 ' "$log") -ge $1 ]] && return; sleep 0.02; done; echo TIMEOUT; }
stop() { kill -TERM $n; wait $n; }
if [[ $3 = start ]]; then
    for apps in tasks tasks,files,notebook,indexer,monitor,console; do
        count=$(tr , '\n' <<<"$apps" | grep -vc '^indexer$'); echo -n "$count window(s), ms until the last first frame:"
        for run in 1 2 3 4 5; do launch $apps; frames $count; echo -n " $(($(date +%s%3N) - begin))"; stop; done; echo
    done
else
    launch tasks,notebook; frames 2; sleep 1.5
    for app in tasks notebook; do
        w=$(xdotool search --classname fleet-$app | tail -1)
        for size in "800 768" "1600 1000" "3840 2160"; do
            xdotool windowsize "$w" $size; xdotool windowraise "$w"; xdotool windowfocus "$w"; sleep 0.6
            if [[ $app = tasks ]]; then xdotool mousemove --window "$w" 160 78 click 1; else xdotool mousemove --window "$w" $((${size% *} / 2 + 100)) 300 click 1; fi; sleep 0.3
            mark=$(wc -l <"$log"); xdotool type --delay 60 "the quick brown fox jumps"; sleep 0.3
            tail -n +$((mark + 1)) "$log" | grep "PRESENT.*size=${size/ /x}" | sed -E 's/.*raster_us=([0-9]+) copy_us=([0-9]+)/\1 \2/' | sort -n |
                awk -v a=$app -v s="${size/ /x}" '{r[NR]=$1; c[NR]=$2} END {asort(c); printf "%-9s %-10s frames %3d  draw median %5.1f ms  90%% %5.1f ms  compare and copy median %4.1f ms\n", a, s, NR, r[int((NR+1)/2)]/1000, r[int(NR*0.9)]/1000, c[int((NR+1)/2)]/1000}'
        done
    done
    import -window root "$d/draw.png"
    for p in $(pgrep -x blink_app); do awk '/^Private_Dirty|^Pss:/ {printf "%s %.1f MiB ", $1, $2/1024} END {print ""}' /proc/$p/smaps_rollup; done
    stop
fi
kill $x
