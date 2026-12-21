#!/bin/bash
set -euo pipefail
s=$(dirname "$(realpath "$0")")
# Start at the centre of the screen with Super+F on the first results page.
bash "$s/03-guest.sh" "$1" 'mouse_move -420 -142' wait:2 'mouse_button 1' wait:0.4 'mouse_button 0' wait:18 shot:watch1 wait:24 shot:watch2
