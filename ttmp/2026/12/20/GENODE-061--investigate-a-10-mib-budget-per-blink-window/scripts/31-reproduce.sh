#!/usr/bin/env bash
# GENODE-061. Run via tmux from the prepared source checkout.
# build: fresh worktree and existing Genode SSH distcc service from GENODE-010.
# run: one guest at a time. Optional prefix is for independent reruns.
# collect: archive only these completed series and compare the pixels.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
local=$(realpath "$s/../sources")/local
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
prefix=${2:-}
[[ $prefix =~ ^[[:alnum:]_-]*$ ]]
names=(romclean reduced romref romref2 reduced2 romsix)
test -d repos/gems/experiments/workspace/studio

case ${1:-} in
    build)
        # Changing the host toolchain is unnecessary. The original build
        # also verified an optional remote host-tools stage (22 and 23).
        mkdir -p "$local"
        bash "$s/09-build.sh" prepare
        bash "$s/09-build.sh" compile 5
        bash "$s/09-build.sh" link stock61
        flags=(--vtables --threads --no-nss --codecs --packs --bands --rom-script --decommit)
        python3 -B "$s/14-variant.py" lean61 "${flags[@]}"
        python3 -B "$s/14-variant.py" leanone61 --young-pages 1 "${flags[@]}"
        python3 -B "$s/10-libc.py" cleanfont
        ;;
    run)
        for name in "${names[@]}"; do
            [[ ! -e "$local/$prefix$name" ]] || { echo "Series already exists: $prefix$name" >&2; exit 1; }
        done
        for name in stock61 lean61 leanone61; do test -s "$local/$name/blink_window"; done
        test -s "$local/cleanfont_libc/worker_libc.lib.so"
        # The runner creates a fresh root disk and a disposable overlay for
        # each named series. The single retained image has never been written
        # by a guest. Only the original (no prefix) is used by --play.
        guest() {
            local name=$1
            shift
            python3 -B -u "$s/02-run.py" --series "$prefix$name" "$@"
        }
        common=(--allocator cleanfont --rows 64)
        candidate=(--window leanone61 "${common[@]}")
        hold=()
        if [[ -z $prefix ]]; then hold=(--keep-image); fi
        guest romclean --window lean61 "${common[@]}" --zoom A1
        guest reduced "${candidate[@]}" "${hold[@]}" --zoom --fill A1
        guest romref --window stock61 --zoom --fill A1
        guest romref2 --window stock61 --zoom --fill A1
        guest reduced2 "${candidate[@]}" --zoom --fill A1
        guest romsix "${candidate[@]}" --views --edit-six studio1
        ;;
    collect)
        # Use a fresh prefix when repeating so archived results stay intact.
        a=("$prefix"reduced "$prefix"romref "$prefix"romref2 "$prefix"reduced2)
        python3 -B "$s/12-samples.py" --collect "$prefix"romclean "${a[@]}"
        python3 -B "$s/07-collect.py" --series "$prefix"romsix
        python3 -B "$s/08-growth.py" --series "$prefix"romsix
        python3 -B "$s/29-assess.py" visual "$prefix"romclean "${a[@]}"
        # Preserve exact RGB checks between repeated boots. Record cross-build
        # differences without classifying non-identical frames as a match.
        python3 -B "$s/29-assess.py" filled "$prefix"reduced "$prefix"reduced2
        python3 -B "$s/29-assess.py" filled "$prefix"romref "$prefix"romref2
        python3 -B "$s/33-scroll.py" "$prefix"romref "$prefix"reduced
        python3 -B "$s/29-assess.py" edited realstock6 "$prefix"romsix
        ;;
    *) echo 'Usage: bash 31-reproduce.sh build | run [prefix] | collect [prefix]' >&2; exit 1 ;;
esac
