#!/bin/bash
# Run after 01-engine.sh. The archive and entrypoint must come from one GN output.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
x=repos/gems/experiments
split=$x/split_browser
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
# Recheck the three browser objects in case the shell work changed during a long build.
bash "$s/37-incremental.sh"
python3 -B "$split/proof.py" --graph
"$split/link"
node "$s/04-manager.mjs"
bash "$s/09-ui.sh"
tool/stage-web-tabs
sha256sum build/split-browser/gn/out/obj/genode_browser/entry/entry.o \
    depot/lab/bin/x86_64/web_browser/local/web_browser depot/lab/raw/web_tabs/local/*.pak
tool/pack-sculpt-image fleet hw "${1:-$l/desktop.img}"
