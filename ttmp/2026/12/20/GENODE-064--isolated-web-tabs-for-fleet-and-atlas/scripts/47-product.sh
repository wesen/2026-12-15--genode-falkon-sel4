#!/bin/bash
# On a repeat, confirm the target is a product photo (public pages change).
set -euo pipefail
s=$(dirname "$(realpath "$0")")
name=$1
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
# From 46-type-search.sh the pointer was moved with
# q 'mouse_move -72 197' wait:1.5 shot:target-product
# Proceed only after reviewing that frame.
q 'mouse_button 1' wait:0.3 'mouse_button 0' wait:20 shot:live-product
python3 -Bu "$s/43-live.py" "$name" youtube results
