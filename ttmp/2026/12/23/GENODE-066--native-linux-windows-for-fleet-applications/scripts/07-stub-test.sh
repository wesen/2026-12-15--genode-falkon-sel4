#!/bin/bash
# Test the window program with the stand-in for Blink, on an invisible screen.
# usage: 07-stub-test.sh CHECKOUT ENGINE-DIRECTORY OUTPUT-DIRECTORY
set -u
host=$(realpath "$1")/repos/gems/experiments/host engine=$(realpath "$2") out=$(realpath "$3")
rm -f "$out/stub.log"
export DISPLAY=:246 LC_ALL=C.UTF-8
Xvfb $DISPLAY -screen 0 1000x900x24 >/dev/null 2>&1 & x=$!
sleep 0.7
node "$host/native.mjs" --engine "$engine" --demo --apps tasks >>"$out/stub.log" 2>&1 & n=$!
for ((i = 0; i < 100; i++)); do w=$(xdotool search --class Fleet 2>/dev/null | tail -1); grep -q "STUB state" "$out/stub.log" && [[ $w ]] && break; sleep 0.1; done
xdotool windowfocus "$w"; sleep 0.2
xdotool mousemove 200 150 click 1 click 4 key a key shift+b key ctrl+c key Left key udiaeresis; sleep 0.3
xclip -o -selection clipboard | sed 's/^/clipboard: /' >>"$out/stub.log"; echo >>"$out/stub.log"
echo -n "from outside" | xclip -selection clipboard; xdotool key ctrl+v; sleep 0.3
xdotool windowsize "$w" 640 480; sleep 0.4
import -window "$w" "$out/stub.png"
ps -eo pid,ppid,args | grep -E "[b]link_app|[d]isplay bwrap" | cut -c1-90 >>"$out/stub.log"
xdotool key ctrl+q; sleep 0.5; echo "windows left: $(xdotool search --class Fleet 2>/dev/null | wc -l)" >>"$out/stub.log"
kill -TERM $n 2>/dev/null; wait $n; echo "exit $?" >>"$out/stub.log"
sleep 0.3; echo "processes left: $(pgrep -xc "blink_app|display")" >>"$out/stub.log"
kill $x
