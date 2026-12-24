#!/bin/bash
# Prepare the Chromium tree for a Linux build of Blink. Run from the checkout.
# usage: 01-configure.sh PREPARED-CHECKOUT
set -euo pipefail
from=$(realpath "$1")
[[ -d repos/gems/experiments/blink && $from != "$PWD" ]]
mkdir -p build/blink build/native-v8 depot
[[ -L depot/cproc ]] || ln -s "$from/depot/cproc" depot/cproc
# npm and GN find their earlier results and have nothing left to do.
[[ -d build/blink/webui ]] || cp -a "$from/build/blink/webui" build/blink/webui
[[ -d build/native-v8/gn ]] || cp -a "$from/build/native-v8/gn" build/native-v8/gn
# One generator needs html5lib. The other modules come with Chromium.
mkdir -p build/python
for m in html5lib webencodings six.py; do
    [[ -e build/python/$m ]] || cp -a "$from"/build/venv/lib/python3*/site-packages/$m build/python/ 2>/dev/null || cp -a /usr/lib/python3/dist-packages/$m build/python/
done
# Genode's Chromium archive lacks some sources. GENODE-016 lists their digests.
mkdir -p build/headless-lab
for part in downloads sources; do
    [[ -d build/headless-lab/$part ]] || cp -a "$from/build/headless-lab/$part" build/headless-lab/
done
grep headless-lab "$(dirname "$(realpath "$0")")"/../../../18/GENODE-016--*/scripts/inputs.sha256 | sha256sum --check --quiet
PYTHONPATH=$PWD/build/python /usr/bin/python3 -B repos/gems/experiments/blink/configure.py --desktop --browser --linux
