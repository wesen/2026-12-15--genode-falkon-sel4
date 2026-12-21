#!/bin/bash
# One-time cleanup for the recorded, isolated GENODE-063 build.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
l=$(realpath "$s/../sources/local")
src=/home/manuel/code/others/sculpt-lab/source
work=/home/manuel/code/others/sculpt-lab/g63
cd "$src"
test "$(git -C "$work" rev-parse HEAD)" = f74d0f7c9ca8861931f4d5f382216148bb1d1750
test "$(git -C "$work" branch --show-current)" = genode-063-desktop
test -z "$(git -C "$work" status --porcelain)"
git merge-base --is-ancestor f74d0f7c9ca8861931f4d5f382216148bb1d1750 HEAD
for log in accept retained v8clean uu-clean; do test "$(tail -n1 "$l/$log.log")" = PASS; done
for run in accept quota reset release retained; do
    if tmux has-session -t "=g63-$run" 2>/dev/null; then exit 1; fi
done
test "$(head -n1 "$l/uitest3.log")" = /tmp/g63.pUp3pgUJ
sha256sum -c - <<< "c1a09d00e7ce4a288be422c63e00056cf7babe47efecdabff7672be3dd633cb9  $l/desktop.img"
qemu-img info --backing-chain "$l/desktop.img"
base=depot/genodelabs/image/sculpt-pc-2026-12-20
# sculpt_image.run copied this unlabelled intermediate into the shared image cache.
cmp "$work/build/hw/var/run/sculpt_image.img" "$base.img"
diff -qr "$work/build/hw/var/run/sculpt_image/boot" "$base"
df -h .
du -s -B1 "$work" "$l" "$base.img" "$base" /tmp/g63.pUp3pgUJ
rm -- "$base.img" "$l"/{initial,default-quota,option-only}/desktop.img "$l"/preview.img "$l"/preview.img.sha256 "$l/compare-ix0Qgha5/worker"
rmdir "$l/compare-ix0Qgha5"
rm -r -- "$base" /tmp/g63.pUp3pgUJ
git worktree remove "$work"
df -h .
du -s -B1 "$l" "$l/desktop.img"
qemu-img info --backing-chain "$l/desktop.img"
test -x repos/gems/experiments/workspace/node_modules/.bin/esbuild
python3 -B "$s/06-trial.py" --help >/dev/null
python3 -B "$s/22-acceptance.py"
