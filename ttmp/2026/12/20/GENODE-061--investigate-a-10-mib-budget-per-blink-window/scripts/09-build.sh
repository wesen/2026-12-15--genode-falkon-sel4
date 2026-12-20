#!/bin/bash
# Run from the prepared Genode source checkout. Use tmux, as in the diary.
# 09-build.sh prepare | compile [JOBS] | layout | link NAME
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
    compile|link|layout)
        cd "$work"
        test "$(git rev-parse HEAD)" = "$pin"
        if [[ $1 == compile ]]; then
            # As in GENODE-060. The desktop uu provides 32 distcc slots.
            sed -e "s|^here=.*|here=$prev|" \
                -e "/chmod +x .*work\/link/a install -m 755 $ticket/scripts/17-link.sh \"\$work/link\"" \
                "$prev/09-compile.sh" >build/blink/compile61.sh
            grep -Fq '/scripts/17-link.sh' build/blink/compile61.sh
            bash build/blink/compile61.sh "$src" "${2:-32}"
        else
            # Reconstruct GENODE-056's placement without depending on its
            # ignored build outputs. Verify the original bytes before use.
            python3 -B "$prev"/../../GENODE-053--*/scripts/03-unwind.py build/blink/split.ld
            patch --batch --fuzz=0 build/blink/split.ld -o build/blink/tables.ld \
                -i "$ticket/scripts/tables.patch"
            echo '9d0bf47c85ceb2f50effbd29b7412c0548a74ac23873ec58e8dce5b2e577ed0f  build/blink/tables.ld' | sha256sum -c
            if [[ $1 == link ]]; then
                sed -e "s|^here=.*|here=$prev|" \
                    -e 's|^    layout=.*tables.ld).*|    layout=$PWD/build/blink/tables.ld|' \
                    "$prev/10-link.sh" >build/blink/link61.sh
                grep -Fxq '    layout=$PWD/build/blink/tables.ld' build/blink/link61.sh
                bash build/blink/link61.sh "$src" "$ticket/sources/local/$2" memory
            fi
        fi
        ;;
    *) exit 1 ;;
esac
