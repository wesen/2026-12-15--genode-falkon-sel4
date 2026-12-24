#!/bin/bash
# Build to a separate path while exercising the original disk in QEMU.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
bash "$s/38-finish.sh" "$s/../sources/local/candidate.img"
