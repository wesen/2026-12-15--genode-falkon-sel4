#!/bin/bash
# Work in both shells: type, switch, close, crash, change the size, end.
# usage: 04-use.sh CHECKOUT OUTPUT-DIRECTORY
root=$(realpath "$1"); mkdir -p "$2"; out=$(realpath "$2") screen=${SCREEN:-274} bad=0
. "$(dirname "$(realpath "$0")")/desktop.sh"
go() { xdotool key alt+space; sleep 0.3; xdotool type --delay 15 "$1"; sleep 0.2; xdotool key Return; sleep 0.4; }
first=$(windows)
go tasks; xdotool key alt+f; sleep 0.5; click 90 128; xdotool type --delay 15 "Buy stamps"; xdotool key Return; sleep 0.5; shot 11-typed
xdotool key alt+f; sleep 0.4; shot 12-tiles
xdotool key alt+w; sleep 0.9; shot 13-atlas
result "Atlas keeps the processes of all windows" "$(windows)" "$first"
for i in 1 2 3 4 5 6 7 8 9; do xdotool key alt+w; sleep 0.25; done; sleep 0.8; shot 14-tiles
result "ten changes of the shell end no program" "$(ended)" 0
result "Tiles keeps the processes of all windows" "$(windows)" "$first"
shell=$(pgrep -f 'blink_app --shell' | tail -1)     # inside its sandbox
kill -SEGV "$shell"; sleep 2; shot 15-after-shell-crash
apps() { for p in $(windows); do pgrep -aP $p; done | grep -v -- --shell | awk '{print $1}' | sort | xargs; }
result "a new shell is there" "$(pgrep -cf '^/app/blink_app --shell')" 1
result "the end of the shell leaves the applications alone" "$(windows | wc -w)" "$(echo $first | wc -w)"
go files; xdotool key alt+q; sleep 0.8; shot 16-files-closed
result "Alt+Q closes one application" "$(windows | wc -w)" $(($(echo $first | wc -w) - 1))
xdotool windowsize "$outer" 1200 760; sleep 1; shot 17-smaller
xdotool key alt+w; sleep 0.9; shot 18-smaller-atlas
cc -o "$out/quit" "$(dirname "$(realpath "$0")")/quit.c" -lX11 && "$out/quit" "$outer"; for i in $(seq 40); do kill -0 $n 2>/dev/null || break; sleep 0.1; done
result "closing the outer window ends the launcher" "$(kill -0 $n 2>/dev/null && echo runs || echo ended)" ended
finish; exit $bad
