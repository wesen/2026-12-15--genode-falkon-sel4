#!/bin/bash
# Windows in Atlas: move, resize, focus, a held button, the clipboard, Ctrl+Q, a crash.
# usage: 06-atlas.sh CHECKOUT OUTPUT-DIRECTORY
root=$(realpath "$1"); mkdir -p "$2"; out=$(realpath "$2") screen=${SCREEN:-278} bad=0 EXPECT=2 ARGUMENTS="--apps tasks"
. "$(dirname "$(realpath "$0")")/desktop.sh"
drag() { # from x y to x y
    xdotool mousemove $1 $2 mousedown 1; for i in 1 2 3 4 5 6 7 8; do xdotool mousemove $(($1 + ($3 - $1) * i / 8)) $(($2 + ($4 - $2) * i / 8)); sleep 0.03; done
    xdotool mouseup 1; sleep 0.4; }
xdotool key alt+w; sleep 0.8
drag 300 118 700 178; shot 21-moved
drag 1194 956 1000 700; shot 22-resized
xdotool key alt; sleep 0.5; xdotool type --delay 20 notebook; sleep 0.3; xdotool key Return; sleep 2; shot 23-notebook
result "Notebook was started from the menu" "$(windows | wc -w)" 3
apps() { pgrep -xf '/app/blink_app' | sort -n | xargs; }   # inside their sandboxes, without the shell
click 230 22 0.5; shot 24-tasks-in-front               # Tasks in the bar: focus
click 600 270; xdotool type --delay 15 "only here"     # its input line
xdotool mousemove 620 270 mousedown 1 mousemove 1500 900; sleep 0.2; shot 25-held-outside; xdotool mouseup 1
xdotool key ctrl+a ctrl+c; sleep 0.3
result "the clipboard has the text of Tasks" "$(timeout 2 xclip -o -selection clipboard)" "only here"
click 1400 124 0.5; click 900 166 0.3; xdotool key ctrl+v; sleep 0.5; shot 26-pasted-in-notebook
crash=$(apps | awk '{print $1}'); other=$(apps | awk '{print $2}'); kill -SEGV $crash; sleep 2.5; shot 27-after-crash
result "one application crashed and came back" "$(apps | wc -w)" 2
result "the other one is the same process" "$(apps | tr ' ' '\n' | grep -cx "$other")" 1
xdotool key ctrl+q; sleep 0.8; shot 28-closed
result "Ctrl+Q closes one window" "$(apps | wc -w)" 1
result "and not the shell" "$(pgrep -cf '^/app/blink_app --shell')" 1
echo "$(($(date +%s%3N) - start)) ms"; finish; exit $bad
