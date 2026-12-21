#!/bin/bash
# Resume the same graph, including the two actions whose source roots were repaired.
set -euo pipefail
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
build/venv/bin/python3 repos/gems/experiments/split_browser/generate.py --prepare-only
cd build/split-browser/gn/out
nice -n 10 ninja -f uu.ninja -k 50 -j28 -l40 obj/genode_browser/entry/entry.o \
  genode_browser:browser headless_lib_data.pak headless_lib_strings.pak icudtl.dat
