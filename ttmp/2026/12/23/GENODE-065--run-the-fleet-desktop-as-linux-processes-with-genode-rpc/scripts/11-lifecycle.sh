#!/bin/bash
# Add a task by keyboard, restart the desktop, then update and remove the application.
# usage: 11-lifecycle.sh (run from the checkout); each part runs as COMMAND of 07-desktop.sh
set -eu
here=$(dirname "$(realpath "$0")")
part=${1:-all}
ws=$PWD/repos/gems/experiments/workspace
studio() { (cd "$RUN" && "$ws/studio/studio" --socket operator "$@"); }
expect() { local got; got=$(studio "${@:2}"); [[ $got == *"$1"* ]] && echo "OK: ${*:2:2} -> $1" || { echo "FAIL: ${*:2} gave $got, not $1"; exit 1; }; }
ready() { for ((i = 0; i < 100; i++)); do grep -q "Studio view tasks instance=" "$RUN/log" && break; sleep 0.2; done; expect '"state": "ready"' inspect tasks; sleep 1; }
case $part in
all)
    export STATE=$here/../sources/local/state-lifecycle
    rm -rf "$STATE"
    "$here/07-desktop.sh" lifecycle-1 8 "$here/11-lifecycle.sh" write
    "$here/07-desktop.sh" lifecycle-2 8 "$here/11-lifecycle.sh" read ;;
write)
    expect '"id": "tasks"' install "$ws/studio/apps/tasks"
    expect tasks start tasks
    ready
    xdotool mousemove 300 111 click 1; sleep 0.5
    xdotool type --delay 40 "Run Blink on Linux"; xdotool key Return; sleep 1
    expect '"value": 1' call tasks size null ;;
read)
    expect '"state": "stopped"' list
    # the launcher finds the application by its name
    xdotool mousemove 960 800; sleep 0.3
    xdotool keydown super key space keyup super; sleep 1
    xdotool type --delay 60 tasks; sleep 0.5; xdotool key Return
    ready
    expect '"value": 1' call tasks size null
    import -window root "$OUT-restored.png"
    next=$RUN/next; cp -r "$ws/studio/apps/tasks" "$next"
    sed -i 's/"version": 2/"version": 3/' "$next/manifest.json"
    # sources refer to files of the workspace
    mv "$next" "$ws/studio/apps/.next-$$"; trap 'rm -r "$ws/studio/apps/.next-$$"' EXIT
    expect '"version": 3' reload "$ws/studio/apps/.next-$$"
    expect '"value": 1' call tasks size null
    expect tasks stop tasks
    expect tasks uninstall tasks
    expect '[]' list ;;
esac
