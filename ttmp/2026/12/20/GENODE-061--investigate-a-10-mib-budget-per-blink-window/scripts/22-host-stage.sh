#!/bin/bash
# Run in the prepared source root, in tmux. Extend GENODE-010's existing
# SSH distcc installation for the V8 Linux snapshot generator only.
# usage: 22-host-stage.sh stage | check | clean
set -euo pipefail
work=$(dirname "$(pwd -P)")/b61-stage/build
d=$work/remote
genode=$(cat "$d/server")
[[ $genode =~ ^/tmp/sculpt-compile\.[[:alnum:]]+$ ]]
dir=$d/linux61
ssh_opts=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8)
case "$1" in
stage)
    # A new stage must pass the byte-for-byte probe on this host.
    : >"$d/host-matched"
    mkdir -p "$dir"/{bin,runtime,driver} "$d/linux-state"
    # Mirror the exact GCC, C++ front end and assembler. Preprocessing and
    # linking stay on the laptop. No other compiler or shell is allowed
    # through this SSH-only distccd endpoint.
    cxx=/usr/bin/c++
    cc1=$("$cxx" -print-prog-name=cc1plus)
    cp -L "$cxx" "$dir/bin/c++"
    cp -L "$cc1" /usr/bin/as "$dir/bin/"
    cp -L /lib64/ld-linux-x86-64.so.2 "$dir/runtime/"
    for exe in "$dir"/bin/*; do
        ldd "$exe" | awk '$2=="=>" {print $3}'
    done | sort -u | while read -r lib;do cp -L "$lib" "$dir/runtime/";done
    if [[ -f $d/linux.path ]]; then
        linux=$(cat "$d/linux.path")
    else
        linux=$(ssh "${ssh_opts[@]}" uu 'mktemp -d /tmp/sculpt-v8host61.XXXXXXXX')
    fi
    [[ $linux =~ ^/tmp/sculpt-v8host61\.[[:alnum:]]+$ ]]
    printf '%s\n' "$linux" >"$d/linux.path"
    # distcc sends the canonical host triplet when invoked as c++.
    cmp /usr/bin/c++ /usr/bin/x86_64-linux-gnu-g++
    for exe in c++ cc1plus as;do
        extra=
        if [[ $exe == c++ ]]; then extra="-B$linux/driver/";fi
        printf '#!/bin/sh\nexec %s/runtime/ld-linux-x86-64.so.2 --library-path %s/runtime %s/bin/%s %s "$@"\n' \
            "$linux" "$linux" "$linux" "$exe" "$extra" >"$dir/driver/$exe"
    done
    mv "$dir/driver/c++" "$dir/driver/x86_64-linux-gnu-g++"
    # Same inetd transport as GENODE-010, one process per request on the SSH pipe.
    printf '%s\n' "$linux/driver/x86_64-linux-gnu-g++" >"$dir/allowed"
    cat >"$dir/driver/serve" <<EOF
#!/bin/sh
export DISTCCD_PATH=$linux/driver:/usr/bin:/bin
export DISTCC_CMDLIST=$linux/allowed
exec nice -n 10 "$genode/tools/usr/bin/distccd" --inetd --enable-tcp-insecure --log-file "$linux/server.log"
EOF
    chmod +x "$dir"/driver/*
    (cd "$dir"; sha256sum bin/* driver/* runtime/* allowed >SHA256SUMS)
    rsync -az -e "ssh ${ssh_opts[*]}" "$dir/" "uu:$linux/"
    ssh "${ssh_opts[@]}" uu "cd $linux && sha256sum -c SHA256SUMS"
    # Reuse the Genode-010 SSH dispatcher strategy for this separate compiler.
    cat >"$d/linux-dispatch" <<EOF
#!/bin/bash
set -eu
export DISTCC_DIR="$d/linux-state" DISTCC_SSH="$d/link"
export DISTCC_HOSTS="--localslots_cpp=5 @uu/16:$linux/driver/serve,lzo"
export DISTCC_FALLBACK=0 DISTCC_SKIP_LOCAL_RETRY=1
export PATH=/usr/bin:/bin
exec "$d/tools/usr/bin/distcc" c++ "\$@"
EOF
    chmod +x "$d/linux-dispatch"
    ;;
check)
    linux=$(cat "$d/linux.path")
    [[ $linux =~ ^/tmp/sculpt-v8host61\.[[:alnum:]]+$ ]]
    ssh "${ssh_opts[@]}" uu "cd $linux && sha256sum --quiet -c SHA256SUMS"
    export PATH="$work/venv/bin:$work/utils/usr/bin:/usr/bin:/bin"
    cd "$work/blink/out"
    python3 -B - "$d" <<'PY'
from hashlib import sha256
from pathlib import Path
import shlex
import subprocess as sp
import sys
d = Path(sys.argv[1])
# Use a completed non-empty V8 object, the same GN arguments and source.
target = 'host/obj/v8/torque_generated_definitions/torque_generated_definitions_jumbo_1.o'
cmd = shlex.split(sp.check_output(['ninja','-f','uu.ninja','-t','commands','-s',target],text=True))
assert cmd[0] == '/usr/bin/c++' and cmd[-2:] == ['-o', target]
dest = d/'host-check.o'
changes = {target:str(dest), target+'.d':str(dest)+'.d'}
result = sp.run([d/'linux-dispatch', *(changes.get(a, a) for a in cmd[1:])])
if result.returncode:
    raise SystemExit(f'Linux V8 distcc probe failed: {result.returncode}')
a, b = Path(target).read_bytes(), dest.read_bytes()
for label, v in [('local',a),('remote',b)]:
    print(label, target, len(v), sha256(v).hexdigest())
if not a or a != b:
    raise SystemExit('V8 host compiler output differs')
(d/'host-matched').write_text(sha256(a).hexdigest()+'\n')
print('V8 host objects match')
PY
    ;;
clean)
    # Use only the unique path recorded by stage. Never remove GENODE-010's
    # shared target installation. Call this after the related build exits.
    linux=$(cat "$d/linux.path")
    [[ $linux =~ ^/tmp/sculpt-v8host61\.[[:alnum:]]+$ ]]
    ssh "${ssh_opts[@]}" uu "test -f $linux/SHA256SUMS && du -sh $linux && rm -r -- $linux && test ! -e $linux"
    mv "$d/linux.path" "$d/linux.cleaned"
    : >"$d/host-matched"
    ;;
*) exit 2;;
esac
