#!/bin/bash
# Compile Blink with distcc on uu. Run from the checkout after 08-prepare.sh, in tmux.
# usage: 09-compile.sh PREPARED-CHECKOUT [JOBS] [probe]
# The compiler on uu was staged by GENODE-010 (scripts/09-distcc/stage.sh).
set -euo pipefail
here=$(dirname "$(realpath "$0")")
old=$(realpath "$here"/../../../17/GENODE-010--*/scripts/09-distcc)
from=$(realpath "$1") jobs=${2:-16} host=uu
work=$PWD/build/remote
mkdir -p "$work"/{state,tools/usr/bin}
cp "$from/build/remote/server" "$work/"
cp "$from/build/remote/tools/usr/bin/distcc" "$work/tools/usr/bin/"
# sshd accepts ten sessions on one connection. Spread the jobs over several.
masters=4
cat >"$work/link" <<END
#!/bin/sh
exec /usr/bin/ssh -S "$work/s\$((\$\$ % $masters))" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 "\$@"
END
chmod +x "$work/link"
for ((i = 0; i < masters; i++)); do
    (cd "$work"; ssh -S "s$i" -O check $host 2>/dev/null || ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ServerAliveInterval=30 -M -S "s$i" -fN $host)
done
trap 'for ((i = 0; i < masters; i++)); do (cd "$work"; ssh -S "s$i" -O exit $host 2>/dev/null) || true; done' EXIT
sed "s#@uu.local/5:#@$host/$jobs:#" "$old/dispatch" >"$work/dispatch"
chmod +x "$work/dispatch"
grep -q "@$host/$jobs:" "$work/dispatch"
# The same object from both machines, or no build.
cxx=$PWD/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-g++
(cd "$work"
 echo 'unsigned scaled(unsigned x) { return x*3; }' >probe.cc
 "$cxx" -O1 -MMD -MF local.d -c probe.cc -o local.o
 ./dispatch "$cxx" -O1 -MMD -MF remote.d -c probe.cc -o remote.o
 cmp local.o remote.o && echo "probe objects match")
export PATH=$PWD/build/venv/bin:$PWD/build/utils/usr/bin:$PATH
cd build/blink/out
[[ -e .ninja_log ]] || echo "# ninja log v5" >.ninja_log
python3 "$old/graph.py"
targets=(third_party/blink/genode:document icudtl.dat
    gen/third_party/blink/public/resources/blink_resources.pak
    gen/third_party/blink/public/strings/blink_strings_en-US.pak)
ninja -f uu.ninja -n "${targets[@]}" | tail -1
[[ ${3:-} != probe ]] || exit 0
# Keep going after an error, so that one night finds all of them.
# The load limit keeps this machine usable while host tools compile here.
nice -n 10 ninja -f uu.ninja -k 50 -j"$jobs" -l 40 "${targets[@]}"
echo COMPLETE
