#!/bin/bash
# Tiles, a click and text in Tasks, the palette, Atlas, and back.
# usage: 01-look.sh CHECKOUT OUTPUT-DIRECTORY
root=$(realpath "$1"); mkdir -p "$2"; out=$(realpath "$2") screen=${SCREEN:-271}
. "$(dirname "$(realpath "$0")")/desktop.sh"
shot 01-tiles
xdotool key alt+space; sleep 0.4; xdotool type --delay 20 not; sleep 0.3; shot 02-palette
xdotool key Escape; sleep 0.2; xdotool key alt+w; sleep 0.8; shot 03-atlas
xdotool key alt+w; sleep 0.8; shot 04-tiles-again
finish
