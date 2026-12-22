#!/bin/bash
# Run only in the disposable g64 tree once the primary launcher has passed.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$(realpath "$s/../sources/local")
test "$(git branch --show-current)" = genode-064-tabs
test "$(basename "$PWD")" = g64
grep -q '^PASS$' "$l/launcher.log"
(cd "$l" && sha256sum -c ../desktop.sha256)
image="$l/desktop.img"
qemu-img info --backing-chain "$image"
for id in web64 web65 web66 web67;do
    test ! -S "../$id.sock"
    if tmux has-session -t "=g64-$id" 2>/dev/null;then exit 1;fi
done
for id in candidate ready resolver again newimage;do
    if tmux has-session -t "=g64-$id" 2>/dev/null;then exit 1;fi
done
df -B1 .
files=("$l"/{web64,web65,web66,web67}/session.qcow2
       "$l"/{first-browser.img,second-browser.img,web66/desktop.img}
       build/early/volume build/early/gn/out/{headless_lib_data.pak,headless_lib_strings.pak,icudtl.dat}
       build/early/x86_64/app/web_browser/web_browser
       build/split-browser/x86_64/app/web_browser/web_browser
       build/hw/var/run/{sculpt_image.boot_modules.o,sculpt_image.img})
for f in "${files[@]}";do test -f "$f" && test ! -L "$f";done
# Scoped, generated Ninja outputs and the generated disk staging copy.
dirs=(build/split-browser/gn/out build/blink/out build/hw/var/run/sculpt_image)
for d in "${dirs[@]}";do
  test -d "$d" && test ! -L "$d"
  test "$(realpath "$d")" = "$(pwd -P)/$d"
  test -z "$(git ls-files -- "$d")"
done
# pack-sculpt-image changes partition 3 from GENODE to GENODE* after copying.
# Reproduce exactly that change on a private copy and compare every byte.
probe=$(mktemp "$l/gpt-check.XXXXXXXX")
trap 'unlink "$probe"' EXIT
cp --sparse=always build/hw/var/run/sculpt_image.img "$probe"
sgdisk --change-name='3:GENODE*' "$probe"
cmp "$probe" "$image"
echo "Verified staging image after GPT label change"
unlink "$probe"
trap - EXIT
if lsof -t -- "${files[@]}" 2>/dev/null |grep .;then exit 1;fi
du -sch "${files[@]}" "${dirs[@]}"
if [[ ${1:-} = clean ]];then
   for f in "${files[@]}";do unlink "$f";done
   for d in "${dirs[@]}";do rm -r -- "$d" </dev/null;done
   (cd "$l" && sha256sum -c ../desktop.sha256)
   qemu-img info --backing-chain "$image"
   df -B1 .
fi
