#!/bin/bash
# Once only for a GN tree generated before the private Genode resolver edit.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
tree=$PWD/build/split-browser/gn/tree
if [[ -L $tree/sandbox ]];then
  test "$(readlink "$tree/sandbox")" = "$PWD/build/blink/tree/sandbox"
  mv -T "$tree/sandbox" "$tree/../previous-sandbox-link"
fi
build/venv/bin/python3 repos/gems/experiments/split_browser/generate.py --prepare-only
test -f "$tree/sandbox/linux/services/libc_interceptor.cc"
test ! -L "$tree/sandbox/linux/services/libc_interceptor.cc"
bash "$s/38-finish.sh"
nm -D depot/lab/bin/x86_64/web_browser/local/web_browser |grep -E ' U getaddrinfo$'
