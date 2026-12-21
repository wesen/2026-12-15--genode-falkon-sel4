#!/bin/bash
# Follow the YouTube watch observation with the local deterministic test.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
q(){ bash "$s/03-guest.sh" "$1" "${@:2}"; }
q "$1" 'mouse_move 4 2' wait:1 shot:watch3
port=$(awk '/^port /{print $2}' "$l/media.log")
test -n "$port" && test -f "$l/test.webm"
q "$1" url http://10.0.2.2:$port/
sleep 30
q "$1" shot:media
