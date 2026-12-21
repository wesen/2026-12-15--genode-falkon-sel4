#!/bin/bash
# After the option-only control has completed, test the disk with the corrected reset.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
a=$(realpath "$s/../sources")
l=$a/local
cmp "$l/reset.img.sha256" "$l/desktop.img.sha256"
mkdir "$l/option-only" "$a/option-only"
mv "$l"/{desktop.img,desktop.img.sha256,growth,repeat,mixed} "$l/option-only/"
mv "$a"/{growth.json,repeat.json,mixed.json} "$a/option-only/"
mv "$a/screenshots" "$l/option-only/"
mv "$l/reset.img" "$l/desktop.img"
mv "$l/reset.img.sha256" "$l/desktop.img.sha256"
cp "$l/desktop.img.sha256" "$a/image.sha256"
bash "$s/15-guests.sh"
python3 -B "$s/22-acceptance.py"
