#!/bin/bash
# Freeze only the Genode program, its own headers, packaging and fonts config.
# The team can now develop the independent browser while this old-ABI link runs.
set -euo pipefail
commit=734ea30aadafd7b0a44e48c2f84f2a1cd091a137
snap=$PWD/build/headless-lab/early/snapshot
app=repos/gems/experiments/web_browser
if [[ ! -d "$snap" ]]; then
    mkdir -p "$snap/depot/cproc"
    git archive "$commit" -- "$app" repos/gems/experiments/blink/raw/fonts.conf |
        tar -x -C "$snap"
    ln -sT "$PWD/depot/cproc/api" "$snap/depot/cproc/api"
    ln -sT "$snap/$app/gn" "$snap/genode_browser"
    printf '%s\n' "$commit" > "$snap/revision"
fi
test "$(cat "$snap/revision")" = "$commit"
test -x "$snap/$app/stage"
test -f "$snap/genode_browser/browser.cc"
test -f "$snap/repos/gems/experiments/blink/raw/fonts.conf"
test "$snap/depot/cproc/api" -ef "$PWD/depot/cproc/api"
