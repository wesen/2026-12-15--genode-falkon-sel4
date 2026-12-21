#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
name=$1
origin=http://10.0.2.2:$(awk 'NR==1{print $2}' "$l/fixture.log")
q(){ bash "$s/03-guest.sh" "$name" "$@"; }
op(){ python3 -B "$s/11-operator.py" "$name" "$@"; }
# From the language settings link reached by the first, over-early click
# in 19-early-site's zoomed tab. The search bar is on both pages.
q 'mouse_move -45 1' wait:1 'mouse_button 1' wait:0.3 'mouse_button 0' wait:1 text:notebook wait:2 shot:searchbox 'sendkey ret' wait:19 shot:notebooks
q 'mouse_move -62 206' wait:1.5 'mouse_button 1' wait:0.3 'mouse_button 0' wait:20 shot:product
