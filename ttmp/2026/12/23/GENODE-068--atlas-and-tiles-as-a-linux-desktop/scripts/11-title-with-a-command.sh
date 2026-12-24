#!/bin/bash
# A title with a line break and a command for display. The desktop must not obey it.
# usage: 11-title-with-a-command.sh CHECKOUT [native.mjs options, otherwise --desktop]
# It changes the manifest of Tasks for the time of the run.
cd "$1/repos/gems/experiments" || exit 1; shift
manifest=workspace/studio/apps/tasks/manifest.json screen=${SCREEN:-297} out=$(mktemp -d)
git diff --quiet -- $manifest || { echo "$manifest has changes"; exit 1; }
Xvfb :$screen -screen 0 1600x1000x24 -nolisten tcp >/dev/null 2>&1 & server=$!
trap 'git checkout -q -- $manifest; kill $server; rm -r "$out"' EXIT
python3 - $manifest <<'P'
import json, sys
m = json.load(open(sys.argv[1])); m['title'] = 'Tasks\nclose 0\nclose 1'; json.dump(m, open(sys.argv[1], 'w'))
P
sleep 1
DISPLAY=:$screen node host/native.mjs "${@:---desktop}" --demo --apps tasks,files > "$out/log" 2>&1 & pid=$!
sleep 9
if kill -0 $pid 2>/dev/null; then
    echo "running, windows of applications: $(pgrep -P "$(pgrep -P $pid -x display)" | wc -l) (the shell counts too)"
    DISPLAY=:$screen xwininfo -root -tree | grep -o '"[^"]*": ("fleet[^)]*)' | sort -u
    kill $pid
else echo "ENDED"; fi
wait $pid; grep -vE '^\[|DISPATCH|PRESENT' "$out/log" | head -5
