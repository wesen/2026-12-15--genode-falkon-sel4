#!/bin/bash
# Keep the original runs, then repeat with the same programs and a new Sculpt setting.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
a=$(realpath "$s/../sources")
l=$a/local
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
mkdir "$l/default-quota" "$a/default-quota"
mv "$l"/{desktop.img,desktop.img.sha256,growth,repeat,mixed} "$l/default-quota/"
mv "$a"/{growth.json,repeat.json,mixed.json,build.txt,image.sha256} "$a/default-quota/"
mv "$a/screenshots" "$l/default-quota/"
tool/pack-sculpt-image fleet hw "$l/desktop.img"
cmp "$l/desktop.img.sha256" "$a/default-quota/image.sha256"
bash "$s/15-guests.sh"
