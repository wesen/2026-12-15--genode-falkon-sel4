#!/bin/bash
# Run from the prepared Genode source checkout. Use tmux, as in the diary.
# 09-build.sh prepare | compile | link NAME
set -euo pipefail
src=$(pwd -P)
work=$(dirname "$src")/b61-stage
ticket=$(dirname "$(dirname "$(realpath "$0")")")
prev=$(realpath "$ticket"/../../19/GENODE-060--*/scripts)
pin=e9d3b36147b8a225de9b015bdb1a540d7165bd02
case "$1" in
    prepare)
        git worktree add --detach "$work" "$pin"
        cd "$work"
        bash "$prev/08-prepare.sh" "$src"
        ;;
    compile|link)
        cd "$work"
        test "$(git rev-parse HEAD)" = "$pin"
        if [[ $1 == compile ]]; then
            # As in GENODE-060. The desktop uu provides 32 distcc slots.
            bash "$prev/09-compile.sh" "$src" 32
        else
            bash "$prev/10-link.sh" "$src" "$ticket/sources/local/$2" memory
        fi
        ;;
    *) exit 1 ;;
esac
