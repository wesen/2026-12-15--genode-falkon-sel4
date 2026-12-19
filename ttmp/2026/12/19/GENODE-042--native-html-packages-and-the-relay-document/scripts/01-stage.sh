#!/bin/bash
# Stage documents and Fleet, then refresh a derived image, leaving the packed seed intact.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
day=$(realpath "$here"/../../../18)
out=$(realpath "$here"/../sources/local)
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:/home/manuel/.local/bin:/home/manuel/.local/share/pnpm:/home/manuel/.nvm/versions/node/v24.18.0/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin"
e=repos/gems/experiments
studio=$e/workspace/studio
slop=/home/manuel/code/wesen/slop-computer
mkdir -p "$out/staged"
node "$studio"/relay/build.mjs "$slop" "$out/staged" "${2:-}"
if test -f "$studio/desktop-notes/build.mjs";then
    node "$studio/desktop-notes/build.mjs" "$slop" "$out/staged"
    cp "$out/staged/notes.html" "$out/staged/desktop_notes.html"
fi
python3 -B "$studio"/fleet/stage.py "$out/staged"
bash "$day"/GENODE-021--*/scripts/03-refresh.sh "$out/relay42" "$1" depot/lab/bin/x86_64/{blink_window/local/blink_window,desktop_shell/local/desktop_shell} depot/lab/raw/{manager,fleet}/local/service.js depot/lab/raw/desktop_shell/local/index.html depot/lab/raw/fleet/local/{relay,relay_preview,desktop_notes}.html
