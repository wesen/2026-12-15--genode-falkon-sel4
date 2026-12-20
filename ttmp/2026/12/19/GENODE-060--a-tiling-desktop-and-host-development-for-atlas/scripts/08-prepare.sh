#!/bin/bash
# Give this checkout a Blink output tree of its own. Run from its root.
# usage: 08-prepare.sh PREPARED-CHECKOUT
# Sources, depot archives and the SDK are only linked. Nothing is written there.
set -euo pipefail
from=$(realpath "$1")
[[ -d repos/gems/experiments/blink && $from != "$PWD" ]]
mkdir -p build/blink depot/lab depot/var
link() { [[ -L $2 ]] || ln -s "$1" "$2"; }
link "$(realpath "$from/build/utils")" build/utils
link "$(realpath "$from/build/venv")" build/venv
for user in cproc genodelabs; do link "$from/depot/$user" "depot/$user"; done
link "$from/depot/cproc/api" depot/lab/api
# The generators of Chromium's web pages, as npm installed them before.
[[ -d build/blink/webui ]] || cp -a "$from/build/blink/webui" build/blink/webui
# npm leaves nothing to do, so this needs no network.
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
# Genode's Chromium archive lacks some sources. GENODE-016 lists their digests.
mkdir -p build/headless-lab
for part in downloads sources; do
    [[ ! -d $from/build/headless-lab/$part || -d build/headless-lab/$part ]] || cp -a "$from/build/headless-lab/$part" build/headless-lab/
done
grep headless-lab "$(dirname "$(realpath "$0")")"/../../../18/GENODE-016--*/scripts/inputs.sha256 | sha256sum --check --quiet
python3 repos/gems/experiments/blink/configure.py --browser
