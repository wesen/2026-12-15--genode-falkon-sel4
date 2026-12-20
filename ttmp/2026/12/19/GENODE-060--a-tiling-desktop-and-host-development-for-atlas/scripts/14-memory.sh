#!/bin/bash
# Boot an image on a fresh disk, start the sample desktop, and record what Genode charges
# each component twelve seconds later. The guest and its disk are removed afterwards.
# usage, from the Genode checkout: 14-memory.sh IMAGE-NAME RUN-NAME
set -euo pipefail
here=$(dirname "$(realpath "$0")")
out=$(realpath "$here/../sources/local")
for i in $(seq 60); do flock -n /tmp/genode-fleet.lock true && break; sleep 0.25; done
rm -f "$out/$2.qcow2"
bash "$here/03-run.sh" "$1" "$2" >/dev/null
node "$here/07-fill.mjs" "$2" >/dev/null
G=$2; source "$here/04-guest.sh"
hmp 'sendkey f12' wait:12 >/dev/null
op inspect monitor | python3 -c '
import json,re,sys
text=json.load(sys.stdin)["report"]
open(sys.argv[2]+"/"+sys.argv[1]+".report","w").write(text)
kib={}; caps={}; name=None
for line in text.splitlines():
    m=re.match(r"\s*\+ child (\w+)",line)
    if m: name=m[1]
    m=re.match(r"\s*\+ (ram|caps)\s.*used: (\d+)([KMG]?)",line)
    if m and name:
        if m[1]=="ram": kib[name]=int(m[2])*{"":1/1024,"K":1,"M":1024,"G":1048576}[m[3]]
        else: caps[name]=int(m[2])
ui=[n for n in kib if n.endswith("_ui")]; w=[n for n in kib if n not in ui]
f=lambda ns: sum(kib[n] for n in ns)/1024
print(sys.argv[1],"windows %.2f MiB, workers %.2f MiB, caps %d |"%(f(ui),f(w),sum(caps.values()))," ".join("%s %.2f"%(n,kib[n]/1024) for n in ui))
' "$G" "$out"
hmp quit >/dev/null 2>&1 || true
rm -f "$out/$2.qcow2"
