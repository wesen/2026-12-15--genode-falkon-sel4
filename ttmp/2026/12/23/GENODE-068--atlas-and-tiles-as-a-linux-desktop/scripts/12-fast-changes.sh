#!/bin/bash
# Press Alt+W twice without a pause in Atlas. Tasks must keep its size of 800 x 768.
# usage: 12-fast-changes.sh CHECKOUT [ROUNDS]
cd "$1/repos/gems/experiments/host" || exit 1
screen=${SCREEN:-298} log=$(mktemp) rounds=${2:-6} good=0
Xvfb :$screen -screen 0 1600x1000x24 -nolisten tcp >/dev/null 2>&1 & server=$!
sleep 1; export DISPLAY=:$screen
BLINK_FRAMES=1 node native.mjs --desktop --demo --apps tasks > "$log" 2>&1 & pid=$!
trap 'kill $pid; wait $pid; kill $server; rm "$log"' EXIT
size() { grep -o 'PRESENT.*size=[0-9x]*' "$log" | sed 's/.*size=//' | grep -v 1600x1000 | tail -1; }
sleep 7; xdotool mousemove 700 500 click 1; sleep .5
echo "in Tiles: $(size)"; xdotool key alt+w; sleep 1.5; echo "in Atlas: $(size)"
for ((i = 0; i < rounds; ++i)); do xdotool key --delay "$((i * 8 + 1))" alt+w alt+w; sleep 1; s=$(size); echo -n "$s "; [ "$s" = 800x768 ] && ((++good)); done
echo; echo "$good of $rounds right"
