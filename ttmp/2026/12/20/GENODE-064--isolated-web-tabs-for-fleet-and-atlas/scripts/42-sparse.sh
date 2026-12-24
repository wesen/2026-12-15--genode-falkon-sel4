#!/bin/bash
# The retained Fleet Chromium tree redirects PartitionAlloc and Gin to genode_pool.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
tools=$(echo "$s"/../../../17/GENODE-010--*)/scripts/09-distcc
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
build/venv/bin/python3 repos/gems/experiments/split_browser/generate.py --sparse-pool
cd build/split-browser/gn/out
python3 "$tools/graph.py"
python3 -B ../../../remote/host-graph.py
ninja -n -f uu.ninja obj/genode_browser/entry/entry.o genode_browser:browser headless_lib_data.pak headless_lib_strings.pak icudtl.dat |tail -15
