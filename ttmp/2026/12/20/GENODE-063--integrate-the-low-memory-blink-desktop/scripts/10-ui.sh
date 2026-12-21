#!/bin/bash
# Run from a prepared tree. The standalone desktop test selects Sketch from
# an in-process menu. Fleet instead obtains a catalog from the manager.
set -euo pipefail
x=$PWD/repos/gems/experiments
scratch=$(mktemp -d /tmp/g63.XXXXXXXX)
echo "$scratch"
(
    cd "$x/workspace"
    pnpm run check
    pnpm test
)
(
    cd "$x/desktop_shell/ui"
    pnpm run build
    node test.mjs
)
cd "$x/host"
env -i HOME="$scratch" TMPDIR="$scratch" PATH="$PATH" CHROME=/usr/bin/google-chrome \
    node --test test.mjs test-apps.mjs
