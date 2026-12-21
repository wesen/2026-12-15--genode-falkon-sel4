#!/bin/bash
# Validate deployment while compiling. No HTML control claims for this older binary.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$s/../sources/local
old=$1/build/split-browser/split-04.img
mkdir -p build/early/{gn/out,x86_64/app/web_browser}
part=$(sgdisk -i 3 "$old")
start=$(awk '/First sector:/ {print $3}' <<<"$part")
length=$(awk '/Partition size:/ {print $3}' <<<"$part")
dd if="$old" of=build/early/volume bs=1M iflag=skip_bytes,count_bytes \
    skip=$((512*start)) count=$((512*length)) conv=sparse status=none
for file in icudtl.dat headless_lib_data.pak headless_lib_strings.pak;do
    debugfs -R "dump /depot/lab/raw/web_browser/local/$file build/early/gn/out/$file" build/early/volume
done
debugfs -R 'dump /depot/lab/bin/x86_64/web_browser/local/web_browser build/early/x86_64/app/web_browser/web_browser' build/early/volume
sha256sum build/early/x86_64/app/web_browser/web_browser
sed -e 's,build/split-browser/,build/early/,g' tool/stage-web-tabs >build/early-stage
python3 -B build/early-stage
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
tool/pack-sculpt-image fleet hw "$l/early.img"
