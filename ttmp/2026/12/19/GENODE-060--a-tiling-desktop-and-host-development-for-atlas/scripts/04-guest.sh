# Source this in the Genode checkout: G=<run name>, then op, hmp and shot.
here=$(dirname "$(realpath "${BASH_SOURCE[0]}")")
studio=$PWD/repos/gems/experiments/workspace/studio
monitor=$(realpath "$here"/../../../17/GENODE-006--*/scripts/04-monitor.py)
frames=$(realpath "$here/../sources/local")/frames
mkdir -p "$frames"
op() { python3 -B "$studio/studio" --socket "../$G.operator" "$@"; }
hmp() { python3 -B "$monitor" --frames "$frames" "$G" "$@"; }
shot() { rm -f "$frames/$G-$1.png"; hmp "shot:$G-$1"; }
