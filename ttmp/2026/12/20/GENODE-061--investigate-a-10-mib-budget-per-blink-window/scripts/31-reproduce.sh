#!/usr/bin/env bash
# GENODE-061. Run via tmux from the prepared source checkout.
# build: fresh worktree and existing Genode SSH distcc service from GENODE-010.
# run: one guest at a time. Optional prefix is for independent reruns.
# collect: archive only these completed series and compare the pixels.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
local=$(realpath "$s/../sources")/local
export PATH="$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH"
# The historical, small-stack comparison is opt-in. The current image
# keeps the upstream Chromium stack selection and the guarded raster.
study=no
if [[ ${1:-} == --small-stacks ]]; then study=yes; shift; fi
prefix=${2:-}
[[ $prefix =~ ^[[:alnum:]_-]*$ ]]
names=(normal normal2 normalsix normalprobe)
programs=(normal61 normalobs61)
if [[ $study == yes ]]; then
    names=(romclean reduced romref romref2 reduced2 romsix churnlist wholelist churnone borderlist purgefull activeone visible activesix)
    programs=(stock61 lean61 leanone61 startone61 key61 edged61 active61)
fi
test -d repos/gems/experiments/workspace/studio

case ${1:-} in
    build)
        # Changing the host toolchain is unnecessary. The original build
        # also verified an optional remote host-tools stage (22 and 23).
        mkdir -p "$local"
        bash "$s/09-build.sh" prepare
        bash "$s/09-build.sh" compile 5
        bash "$s/09-build.sh" link stock61
        python3 -B "$s/10-libc.py" fontrom
        python3 -B "$s/10-libc.py" cleanfont
        flags=(--vtables --no-nss --codecs --packs --bands --rom-script --decommit)
        if [[ $study == no ]]; then
            flags+=(--young-pages 1 --border --schedule)
            python3 -B "$s/14-variant.py" normal61 "${flags[@]}"
            python3 -B "$s/14-variant.py" normalobs61 --detail "${flags[@]}"
            exit 0
        fi
        flags+=(--threads)
        python3 -B "$s/14-variant.py" lean61 "${flags[@]}"
        python3 -B "$s/14-variant.py" leanone61 --young-pages 1 "${flags[@]}"
        python3 -B "$s/14-variant.py" startone61 --young-pages 1 --detail "${flags[@]}"
        python3 -B "$s/14-variant.py" key61 --young-pages 1 --detail --manual "${flags[@]}"
        python3 -B "$s/14-variant.py" edged61 --young-pages 1 --border "${flags[@]}"
        python3 -B "$s/14-variant.py" active61 --young-pages 1 --border --schedule "${flags[@]}"
        ;;
    run)
        for name in "${names[@]}"; do
            [[ ! -e "$local/$prefix$name" ]] || { echo "Series already exists: $prefix$name" >&2; exit 1; }
        done
        for name in "${programs[@]}"; do test -s "$local/$name/blink_window"; done
        test -s "$local/fontrom_libc/worker_libc.lib.so"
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
        if [[ $study == no ]]; then
            ui=(--window normal61 --allocator cleanfont --rows 66)
            guest normal "${ui[@]}" "${hold[@]}" --zoom --fill --cycle A1
            guest normal2 "${ui[@]}" --zoom A1
            guest normalsix "${ui[@]}" --views --edit-six studio1
            guest normalprobe --window normalobs61 --allocator fontrom --rows 66 --zoom A1
            exit 0
        fi
        guest romclean --window lean61 "${common[@]}" --zoom A1
        guest reduced "${candidate[@]}" --zoom --fill A1
        guest romref --window stock61 --zoom --fill A1
        guest romref2 --window stock61 --zoom --fill A1
        guest reduced2 "${candidate[@]}" --zoom --fill A1
        guest romsix "${candidate[@]}" --views --edit-six studio1
        observed=(--window startone61 --allocator fontrom --rows 64 --zoom --cycle)
        guest churnlist "${observed[@]}" --fill A1
        guest wholelist --window leanone61 --allocator cleanfont --zoom --fill A1
        guest churnone "${observed[@]}" A1
        # 64 published rows, with one antialiasing guard on each edge.
        guarded=(--allocator cleanfont --rows 66)
        guest borderlist --window edged61 "${guarded[@]}" --zoom --fill A1
        guest purgefull --window key61 --allocator fontrom --rows 64 --zoom --fill --cycle A1
        final=(--window active61 "${guarded[@]}")
        guest activeone "${final[@]}" --zoom --cycle A1
        guest visible "${final[@]}" --zoom --fill --cycle A1
        guest activesix "${final[@]}" --views --edit-six studio1
        ;;
    collect)
        # Use a fresh prefix when repeating so archived results stay intact.
        if [[ $study == no ]]; then
            single=("$prefix"normal "$prefix"normal2 "$prefix"normalprobe)
            python3 -B "$s/12-samples.py" --collect "${single[@]}"
            python3 -B "$s/07-collect.py" --series "$prefix"normalsix
            python3 -B "$s/08-growth.py" --series "$prefix"normalsix
            python3 -B "$s/29-assess.py" visual "${single[@]}"
            python3 -B "$s/29-assess.py" filled romref "$prefix"normal
            python3 -B "$s/33-scroll.py" romref "$prefix"normal
            python3 -B "$s/29-assess.py" transition "$prefix"normal
            python3 -B "$s/29-assess.py" edited realstock6 "$prefix"normalsix
            python3 -B "$s/29-assess.py" balance "$prefix"normalprobe
            exit 0
        fi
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
        checks=("$prefix"churnlist "$prefix"wholelist "$prefix"churnone "$prefix"borderlist
                "$prefix"purgefull "$prefix"activeone "$prefix"visible)
        python3 -B "$s/12-samples.py" --collect "${checks[@]}"
        python3 -B "$s/29-assess.py" visual "${checks[@]}"
        python3 -B "$s/29-assess.py" filled "$prefix"romref "$prefix"wholelist "$prefix"borderlist "$prefix"visible
        python3 -B "$s/33-scroll.py" "$prefix"romref "$prefix"wholelist "$prefix"borderlist "$prefix"visible
        python3 -B "$s/29-assess.py" cycle "$prefix"churnone "$prefix"churnlist "$prefix"purgefull
        python3 -B "$s/29-assess.py" transition "$prefix"churnone "$prefix"churnlist "$prefix"purgefull "$prefix"activeone "$prefix"visible
        python3 -B "$s/07-collect.py" --series "$prefix"activesix
        python3 -B "$s/08-growth.py" --series "$prefix"activesix
        python3 -B "$s/29-assess.py" edited realstock6 "$prefix"romsix "$prefix"activesix
        ;;
    *) echo 'Usage: bash 31-reproduce.sh [--small-stacks] {build|run|collect} [prefix]' >&2; exit 1 ;;
esac
