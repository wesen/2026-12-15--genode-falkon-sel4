#!/bin/bash
# Input to pixel, in a separate window, in Tiles and in Atlas, one after the other.
# usage: 08-latency.sh CHECKOUT DIRECTORY
root=$(realpath "$1"); mkdir -p "$2"; top=$(realpath "$2"); here=$(dirname "$(realpath "$0")")
gcc -O2 -Wall "$here/08-latency.c" -o "$top/latency" -lX11 -lXtst || exit 1
(   export DISPLAY=:291; Xvfb :291 -screen 0 1600x1000x24 >/dev/null 2>&1 & x=$!; until xdpyinfo >/dev/null 2>&1; do sleep 0.05; done
    node "$root/repos/gems/experiments/host/native.mjs" --demo --apps tasks >"$top/window.log" 2>&1 & n=$!
    until grep -q 'PRESENT frame=1 ' "$top/window.log"; do sleep 0.05; done; sleep 1.5
    w=$(xdotool search --classname fleet-tasks | tail -1); xdotool windowsize "$w" 1600 1000; sleep 1; xdotool windowfocus "$w"
    xdotool mousemove 200 76 click 1; sleep 0.5; import -window root "$top/window.png"
    echo "separate window 1600 x 1000, key: $("$top/latency" key 20 62 700 26 80)"; kill $n; wait $n; kill $x )
export EXPECT=2 ARGUMENTS="--apps tasks"
out=$top screen=292; . "$here/desktop.sh"
xdotool key alt+f; sleep 0.5; click 200 128 0.5; shot tiles
echo "Tiles, Tasks in the whole window, key: $("$top/latency" key 20 114 700 26 80)"
xdotool key alt+w; sleep 1; click 200 208 0.3; xdotool key ctrl+a Delete; sleep 0.3; shot atlas
echo "Atlas, Tasks 800 x 768, key: $("$top/latency" key 20 200 700 40 80)"
echo "Atlas, moving that window: $("$top/latency" move 300 118 0 104 1600 30 80)"; shot atlas-moved
echo "load: $(cut -d" " -f1-3 /proc/loadavg)"; finish
