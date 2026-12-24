#!/bin/bash
# Open an application by keyboard and type a text. Runs as COMMAND of 07-desktop.sh.
# usage: 08-open-notes.sh [APPLICATION [TEXT]]
set -eu
app=${1:-notes} text=${2:-}
xdotool mousemove 960 800; sleep 0.5
xdotool keydown super key space keyup super; sleep 1.5
import -window root "$OUT-launcher.png"
xdotool type --delay 60 "$app"; sleep 1
xdotool key Return
for ((i = 0; i < 40; i++)); do
    sleep 0.5
    grep -qi "first frame" <(grep "fleet ->" "$RUN/log") && break
done
echo "first frame of the application after about $((i / 2)) s"
sleep 3
if [[ -n $text ]]; then xdotool type --delay 40 "$text"; sleep 3; fi
