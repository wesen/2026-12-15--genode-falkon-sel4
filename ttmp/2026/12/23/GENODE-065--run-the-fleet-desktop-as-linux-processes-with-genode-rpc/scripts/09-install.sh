#!/bin/bash
# Install and start applications through the operator socket. Runs as COMMAND of 07-desktop.sh.
# usage: 09-install.sh APPLICATION... (names of directories in workspace/studio/apps)
set -eu
ws=$PWD/repos/gems/experiments/workspace
cd "$RUN" # the path of a Unix socket is limited to 107 characters
studio() { "$ws/studio/studio" --socket operator "$@"; }
for app in "$@"; do
    begin=$(date +%s%N)
    studio install "$ws/studio/apps/$app" | cut -c1-150
    studio start "$app" >/dev/null
    for ((i = 0; i < 100; i++)); do
        studio inspect "$app" | grep -q '"state": "ready"' && break
        sleep 0.2
    done
    if grep -q '"window": true' "$ws/studio/apps/$app/manifest.json"; then
        for ((i = 0; i < 100; i++)); do
            grep -q "Studio view $app instance=" log && break
            sleep 0.2
        done
    fi
    echo "$app ready after $((($(date +%s%N) - begin) / 1000000)) ms"
done
studio list | cut -c1-400
sleep 2
