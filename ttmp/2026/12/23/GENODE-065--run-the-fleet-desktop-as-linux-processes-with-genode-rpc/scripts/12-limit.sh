#!/bin/bash
# Record how many descriptors core holds while applications are started one after another.
# Runs as COMMAND of 07-desktop.sh. usage: 12-limit.sh APPLICATION...
set -u
ws=$PWD/repos/gems/experiments/workspace
for p in $(pgrep -x core); do [[ $(readlink "/proc/$p/cwd") == "$(realpath "$RUN")" ]] && core=$p; done
count() { ls "/proc/$core/fd" | wc -l; }
grep "open files" "/proc/$core/limits"
echo "desktop without applications: $(count)"
cd "$RUN" # the path of a Unix socket is limited to 107 characters
for app in "$@"; do
    begin=$(date +%s%N) highest=0
    (timeout 6 "$ws/studio/studio" --socket operator install "$ws/studio/apps/$app" &&
     timeout 6 "$ws/studio/studio" --socket operator start "$app") >/dev/null 2>&1 &
    for ((i = 0; i < 40; i++)); do
        n=$(count); ((n > highest)) && highest=$n
        grep -q "Fleet $app ready epoch=" log && break
        sleep 0.1
    done
    if grep -q "Fleet $app ready epoch=" log; then state=ready; else state="NOT READY"; fi
    ms=$((($(date +%s%N) - begin) / 1000000))
    # the window needs more after its worker is ready
    for ((i = 0; i < 15; i++)); do n=$(count); ((n > highest)) && highest=$n; sleep 0.1; done
    echo "$app: $state after $ms ms, now $n, highest $highest"
    [[ $state == ready ]] || break
done
grep -vE "re-acquire|PRESENT|DESK|minherit|OPENSSL|sdallocx" log | tail -5 | cut -c1-150
