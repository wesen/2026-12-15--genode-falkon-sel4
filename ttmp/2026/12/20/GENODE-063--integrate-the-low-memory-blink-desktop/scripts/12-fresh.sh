#!/bin/bash
# Discard the preflight inputs by setting the original *test* depot aside.
# Only run in our isolated g63 worktree, never on a user's prepared depot.
set -euo pipefail
test "$(git branch --show-current)" = genode-063-desktop
test ! -e build/preflight-depot
from=$(realpath "$1")
test "$from" != "$PWD"
mv depot/lab build/preflight-depot
mkdir -p depot/lab/{src/js_service,bin/x86_64,raw}
ln -s "$PWD/depot/cproc/api" depot/lab/api
ln -s "$PWD/repos/gems/experiments/js_services" depot/lab/src/js_service/local
cp -a "$from/depot/lab/raw/js_service" depot/lab/raw/
mkdir -p depot/lab/bin/x86_64/js_service
cp -a "$from/depot/lab/bin/x86_64/js_service/local" depot/lab/bin/x86_64/js_service/
sha256sum depot/lab/{raw/js_service/local/icudtl.dat,bin/x86_64/js_service/local/js_service}
