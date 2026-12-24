#!/bin/bash
# Compile Blink on another machine, inside the files of this one.
# usage: 05-build.sh HOST JOBS [NINJA-ARGUMENTS…]
# Run from the checkout after 04-send.sh. Without arguments, build all that a window needs.
set -euo pipefail
host=$1 jobs=$2; shift 2
targets=(third_party/blink/genode:document icudtl.dat
    gen/third_party/blink/public/resources/blink_resources.pak
    gen/third_party/blink/public/strings/blink_strings_en-US.pak)
[[ $# = 0 ]] || targets=("$@")
# The sources are behind two links. The first came with the tree.
depot=$(readlink depot/cproc) sources=$(readlink depot/cproc/src)
ssh -o ServerAliveInterval=30 "$host" bash -s <<END
set -euo pipefail
cd genode-066/root
for d in bin sbin lib lib64; do [[ -e \$d ]] || ln -s usr/\$d \$d; done
mkdir -p proc dev tmp etc '.$depot'
[[ -L '.$depot/src' ]] || ln -s '$sources' '.$depot/src'
[[ -L usr/bin/nodejs ]] || ln -s '$(realpath "$(command -v node)")' usr/bin/nodejs
[[ -e usr/bin/awk ]] || ln -s gawk usr/bin/awk
exec nice -n 5 bwrap --bind . / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --die-with-parent \\
    --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --setenv PYTHONPATH '$PWD/build/python' --setenv PYTHONDONTWRITEBYTECODE 1 \\
    --chdir '$PWD/build/blink/linux' ninja -k 50 -j$jobs ${targets[*]}
END
echo COMPLETE
