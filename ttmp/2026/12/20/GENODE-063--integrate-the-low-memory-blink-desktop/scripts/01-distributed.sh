#!/bin/bash
# Run inside the integration worktree, after GENODE-060/08-prepare.sh.
# The build in the fork also works with local Ninja. This is the optional
# distributed compilation harness on the lab's existing uu installation.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
previous=$(echo "$here"/../../../19/GENODE-060--*/scripts)
proof=$(echo "$here"/../../GENODE-061--*/scripts)
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
mkdir -p build/remote
policy=$here/02-limits.py
if [[ -s build/remote/host-matched ]]; then
    policy=$PWD/build/remote/host-graph.py
    sed 's@host/obj/v8/@host/obj/@g' "$proof/23-host-graph.py" > "$policy"
fi
sed -e "s|^here=.*|here=$previous|" \
    -e "/chmod +x .*work\/link/a install -m 755 $proof/17-link.sh \"\$work/link\"" \
    -e '/^python3 .*graph.py/a python3 -B '"$policy" \
    "$previous/09-compile.sh" > build/remote/compile.sh
sed -i '/^chmod +x .*work\/dispatch/i sed -i "s|@uu/|--localslots_cpp=5 @uu/|" "$work/dispatch"' build/remote/compile.sh
if [[ ${3:-} == native ]]; then
    sed -i -e 's|cd build/blink/out|cd build/native-v8/out|' \
        -e '/^targets=(/,/pak)/c targets=(v8_monolith icudtl.dat)' build/remote/compile.sh
fi
bash build/remote/compile.sh "$@"
