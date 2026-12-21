#!/bin/bash
# Rebuild both programs before composing the final image in a prepared checkout.
# Complete scripts 17 and blink/build first. This step uses the linked window.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
local=$(realpath "$s/../sources/local")
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
x=repos/gems/experiments
"$x/js_services/build"
test -s depot/lab/bin/x86_64/js_service/local/js_service
tool/stage-fleet "$1"
bash "$s/05-packages.sh" documents
tool/pack-sculpt-image fleet hw "$local/desktop.img"
