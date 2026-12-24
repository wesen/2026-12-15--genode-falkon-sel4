#!/bin/bash
# From the final g64 worktree, before removing build intermediates.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
a=$s/../sources
l=$a/local
test "$(git branch --show-current)" = genode-064-tabs
test -z "$(git status --porcelain)"
for id in candidate webtest viewtest replay public2 watch67 media67 times67 launcher gallery7;do
  grep -q '^PASS$' "$l/$id.log"
done
python3 -B "$s/30-summary.py" web66 web67
cp build/split-browser/gn/out/args.gn "$a/browser-args.gn"
{
  git rev-parse HEAD
  grep -E '^Archive |^Direct |^PASS|^Staged |^Checked |^web_browser NEEDED|^[0-9a-f]{64}  depot/lab/' "$l/candidate.log"
  nm -D depot/lab/bin/x86_64/web_browser/local/web_browser | grep ' U getaddrinfo$'
  grep '  depot/lab/bin/x86_64/web_browser/local/web_browser$' "$a/desktop-modules.sha256" | sha256sum -c -
} > "$a/build.txt"
{
  for name in webtest viewtest replay public2 watch67 media67 times67 launcher gallery7;do
    echo "== $name =="
    grep -E '^(PASS|ok |web_[ab] |two-pairs|after-restart|tasks-only|MATCH|tile-|youtube |results |times )' "$l/$name.log"
  done
  for test in amazon-status search-status watch-status;do
    echo "== $test =="
    grep -E '^  "(http|frame|error|address|loading)"' "$l/web67/$test"
  done
  echo '== local VP8 playback =='
  cat "$l/web67/media-stats"
  echo '== serial events with original line numbers =='
  grep -nE 'Web waiting for |Web viewport |Web media |Web grants live=|web_browser navigation origin=https|child "web_[ab]_(ui|render)" requests resources' "$l/web67.log" |
     sed -E 's/\x1b\[[0-9;]*m//g' | tr -d '\r'
  echo '== last sampled browser and renderer peaks in the shopping and watch sequence =='
  for role in ui render;do
    sed '/Web web_a restart epoch=7/q' "$l/web67.log" | grep -F "web_a_$role] Web PD sampled peaks" |tail -1 |tr -d '\r'
  done
} > "$a/acceptance.txt"
