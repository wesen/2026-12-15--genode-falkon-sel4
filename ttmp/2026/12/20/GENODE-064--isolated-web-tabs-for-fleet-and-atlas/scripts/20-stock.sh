#!/bin/bash
# Use the installed Chromium snap with a fresh disposable profile, no desktop sessions.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
p=${1:-$(mktemp -d /home/manuel/snap/chromium/common/g64-stock.XXXXXXXX)}
test ! -e "$p/DevToolsActivePort"
chromium-browser --user-data-dir="$p" --headless --no-first-run --remote-debugging-port=0 about:blank >"$p/probe.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
until test -s "$p/DevToolsActivePort"; do kill -0 "$pid"; sleep 1; done
node "$s/15-sites.mjs" --stock "$(head -1 "$p/DevToolsActivePort")" "${@:2}"
