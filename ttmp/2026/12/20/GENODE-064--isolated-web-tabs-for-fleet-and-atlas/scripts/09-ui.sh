#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
x=$PWD/repos/gems/experiments;ui=$x/desktop_shell/ui;ws=$x/workspace
(cd "$ui";pnpm run check;node "$ws/build.mjs" Desktop;node test.mjs)
for shell in . tiles;do (cd "$ui/$shell" && node "$ws/build.mjs" Fleet); done
(cd "$ui" && node switch/build.mjs)
cp "$ui/dist/desktop.html" depot/lab/raw/desktop_shell/local/index.html
node "$s/10-controls.mjs"
