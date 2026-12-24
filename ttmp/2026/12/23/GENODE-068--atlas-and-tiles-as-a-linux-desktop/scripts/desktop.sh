# Common part of the desktop tests. Source it with: root, out, screen
export DISPLAY=:$screen LC_ALL=C.UTF-8
log=$out/run.log; mkdir -p "$out"; : > "$log"
Xvfb $DISPLAY -screen 0 ${SCREEN_SIZE:-1600x1000}x24 >/dev/null 2>&1 & x=$!
until xdpyinfo >/dev/null 2>&1; do sleep 0.05; done
start=$(date +%s%3N)
node "$root/repos/gems/experiments/host/native.mjs" --desktop --demo ${ARGUMENTS:-} >>"$log" 2>&1 & n=$!
frames() { grep -c 'PRESENT frame=1 ' "$log"; }
until (($(frames) >= ${EXPECT:-5})); do sleep 0.05; kill -0 $n 2>/dev/null || { tail -5 "$log"; kill $x; exit 1; }; done
echo "shell and $((${EXPECT:-5} - 1)) windows after $(($(date +%s%3N) - start)) ms"; sleep 1.5
outer=$(xdotool search --classname fleet-desktop | tail -1); xdotool windowfocus --sync "$outer"
shot() { import -window root "$out/$1.png"; }
click() { xdotool mousemove "$1" "$2"; sleep 0.05; xdotool click 1; sleep "${3:-0.3}"; }
pixel() { import -window root -crop "1x1+$1+$2" -depth 8 txt:- | grep -o '#[0-9A-F]\{6\}' | head -1; }
finish() {
    if kill -0 $n 2>/dev/null; then kill $n; fi; wait $n; echo "exit $?"; sleep 0.3
    echo "left: $(pgrep -c 'blink_app|fleet_|display$') processes"; kill $x
    grep -iE "refused|forbidden|denied|limits|more lines" "$log" | sort | uniq -c | head
}
windows() { pgrep -P "$(pgrep -P $n -x display)" | sort -n | xargs; }   # one sandbox for each window
ended() { grep -a "ended by itself with status" "$log" | grep -vc "status 137"; }
result() { [ "$2" = "$3" ] && echo "good: $1" || { echo "WRONG: $1: $2 instead of $3"; bad=1; }; }
