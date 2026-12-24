#!/bin/bash
# Link blink_app on the build machine and fetch it with its data.
# usage: 08-fetch.sh HOST FONT-DIRECTORY    (run from the checkout)
# Ninja's archive only refers to the object files, so the link happens where they are.
set -euo pipefail
host=$1 fonts=$2 desk=build/blink/linux/desktop code=repos/gems/experiments/blink
mkdir -p $desk/fonts
far=genode-066/root$PWD
rsync -a --delete $code/linux $code/renderer $code/src "$host:$far/$code/"
ssh "$host" bwrap --bind genode-066/root / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --die-with-parent \
    --clearenv --setenv PATH /usr/bin --chdir "$PWD/$code/linux" make ../../../../../$desk/blink_app
rsync -z "$host:$far/$desk/blink_app" "$host:$far/build/blink/linux/icudtl.dat" \
    "$host:$far/build/blink/linux/gen/third_party/blink/public/resources/blink_resources.pak" \
    "$host:$far/build/blink/linux/gen/third_party/blink/public/strings/blink_strings_en-US.pak" $desk/
cp "$fonts"/Vera.ttf "$fonts"/VeraMono.ttf $desk/fonts/
cp $code/raw/fonts.conf $desk/
make -C $code/linux ../../../../../$desk/display
ls -la $desk
