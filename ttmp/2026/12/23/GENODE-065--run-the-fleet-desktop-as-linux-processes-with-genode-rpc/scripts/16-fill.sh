#!/bin/bash
# Fill the list in Tasks and change its last row repeatedly. Prints whether the window survives.
# Runs as COMMAND of 07-desktop.sh. usage: 16-fill.sh ROWS CHANGES
set -u
here=$(dirname "$(realpath "$0")")
ws=$PWD/repos/gems/experiments/workspace rows=$1 changes=$2
cd "$RUN" # the path of a Unix socket is limited to 107 characters
"$ws/studio/studio" --socket operator install "$ws/studio/apps/tasks" >/dev/null
"$ws/studio/studio" --socket operator start tasks >/dev/null
for ((i = 0; i < 60; i++)); do grep -q "Studio view tasks instance=" log && break; sleep 0.1; done
window() { for p in $(pgrep -f 'fleet -> tasks_ui'); do [[ $(readlink "/proc/$p/cwd") == "$(realpath .)" ]] && echo "$p"; done | head -1; }
state() {
    local p; p=$(window)
    [[ -n $p ]] || { echo "$1: window process is gone"; return 1; }
    awk -v at="$1" '/^RssShmem/ {printf "%s: window %d KiB in dataspaces\n", at, $2}' "/proc/$p/status"
}
# The allocator of Blink obtains 128 KiB at a time and attaches at most 32 pages of each.
chunks() {
    local core
    for p in $(pgrep -x core); do [[ $(readlink "/proc/$p/cwd") == "$(realpath .)" ]] && core=$p; done
    echo "$1: $(stat -L -c %s /proc/"$core"/fd/* 2>/dev/null | grep -cx 131072) dataspaces of 128 KiB in the system"
}
state start; chunks start; python3 -B "$here/17-attachments.py"
python3 -B - "$ws/studio" "$rows" "$changes" <<'PY'
import sys, time
sys.path.insert(0, sys.argv[1])
from deploy import exchange
rows, changes = int(sys.argv[2]), int(sys.argv[3])
def call(method, args):
    r, _ = exchange('operator', dict(op='call', id='tasks', method=method, args=args))
    if 'error' in r: raise SystemExit(f'{method}: {r}')
    return r['value']
for n in range(rows): call('add', f'Task number {n + 1} with a title of ordinary length')
print('rows', call('size', None))
for n in range(changes):
    call('toggle', rows); time.sleep(0.05)
PY
sleep 2; state end; chunks end; python3 -B "$here/17-attachments.py"
grep -E "region|quota|exception|terminate|Segm|OOM|exited|exit " log | grep "tasks_ui\|Kernel\|manager" | sort | uniq -c | sort -rn | head -6 | cut -c1-170
