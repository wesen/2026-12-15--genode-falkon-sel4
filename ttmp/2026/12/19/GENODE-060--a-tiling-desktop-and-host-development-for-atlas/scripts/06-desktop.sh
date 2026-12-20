#!/bin/bash
# An image with both window managers, the applications of this checkout and Inter.
# usage, from the Genode checkout: 06-desktop.sh NAME DIRECTORY-OF-10-LINK
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=$(realpath "$here/../sources/local")
template=$(realpath "$here"/../../GENODE-055--*/sources/local/fleet55.img)
m=$out/$1.modules
bash "$here/01-modules.sh" . "$m" both
fonts=(Inter-Regular.otf Inter-Medium.otf Inter-Bold.otf)
cp /usr/share/doc/fonts-inter/copyright "$m/Inter-COPYRIGHT.txt"
# Add the fonts wherever the template names Lato.
window=$(realpath "$2")
part=$(sgdisk -i 3 "$template" | awk '/First sector:/ {print $3}')
for f in pkg/fleet/local/runtime pkg/desktop_shell/local/runtime raw/fleet/local/notes.config raw/desktop_shell/local/desktop_shell.config; do
    debugfs -R "dump /depot/lab/$f $m/$(tr / _ <<<"$f")" "$template?offset=$((512*part))" 2>/dev/null
done
args=()
for f in pkg_fleet_local_runtime pkg_desktop_shell_local_runtime raw_fleet_local_notes.config raw_desktop_shell_local_desktop_shell.config; do
    for font in "${fonts[@]}"; do sed -i "s/^\( *\)+ rom Lato-Regular.ttf$/&\n\1+ rom $font/" "$m/$f"; done
    [[ $f != pkg* ]] || sed -i 's/^\( *\)+ rom Lato-COPYRIGHT.txt$/&\n\1+ rom Inter-COPYRIGHT.txt/' "$m/$f"
    # The windows ask wm for the clipboard.
    [[ $f != pkg_fleet* ]] || sed -i 's/^  + rom config$/&\n  + rom clipboard\n  + report clipboard/' "$m/$f"
    tool/hid check "$m/$f" 2>/dev/null
    [[ $(grep -c 'rom Inter-.*otf' "$m/$f") == 3 ]]
    path=${f/_local_/\/local\/}
    args+=("${path/_//}=$m/$f")
done
for pkg in fleet desktop_shell; do
    for font in "${fonts[@]}"; do args+=("raw/$pkg/local/$font=/usr/share/fonts/opentype/inter/$font"); done
    args+=("raw/$pkg/local/Inter-COPYRIGHT.txt=$m/Inter-COPYRIGHT.txt")
done
# Sculpt copies /config/VERSION over its own configuration at boot. The core image of the
# template says 26.10. The VERSION file of the checkout differs.
# A .sculpt file names the source of each part, here deploy/fleet for deploy.
version=26.10
bash "$here/02-image.sh" "$template" "$1" \
    raw/fleet/local/index.html="$m/studio.html" raw/fleet/local/service.js="$m/worker.js" \
    raw/manager/local/service.js="$m/manager.js" raw/desktop_shell/local/index.html="$m/shell.html" \
    bin/x86_64/blink_window/local/blink_window="$window/blink_window" \
    bin/x86_64/html_wm/local/wm="$window/wm" \
    raw/blink_window/local/blink_resources.pak="$window/blink_resources.pak" \
    raw/blink_window/local/blink_strings_en-US.pak="$window/blink_strings_en-US.pak" \
    "/config/$version/deploy=repos/gems/sculpt/deploy/fleet" "${args[@]}"
