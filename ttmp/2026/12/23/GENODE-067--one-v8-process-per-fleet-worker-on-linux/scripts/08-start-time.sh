#!/bin/bash
# Time from the command to the first frames of four windows, two versions in turns.
# usage: 08-start-time.sh ROUNDS NAME=EXPERIMENTS-DIRECTORY,ENGINE-DIRECTORY …
rounds=$1; shift; export DISPLAY=:259; log=$(mktemp)
Xvfb $DISPLAY -screen 0 1600x1000x24 >/dev/null 2>&1 & x=$!; sleep 0.7
for ((r = 0; r < rounds; r++)); do for v in "$@"; do
    dirs=${v#*=}; start=$(date +%s%3N); : >"$log"
    node "${dirs%,*}/host/native.mjs" --engine "${dirs#*,}" --demo --apps tasks,files,monitor,notebook,indexer >>"$log" 2>&1 & n=$!
    until (($(grep -c 'PRESENT frame=1 ' "$log") >= 4)); do sleep 0.01; kill -0 $n || exit 1; done
    echo "${v%%=*} $(($(date +%s%3N) - start))"; sleep 0.6; kill $n; wait $n
done; done | sort -k1,1 -k2,2n | awk '{a[$1] = a[$1] " " $2; v[$1, ++c[$1]] = $2} END {for (k in a) print k ": median " v[k, int((c[k] + 1) / 2)] " ms, all" a[k]}'
kill $x; rm "$log"
