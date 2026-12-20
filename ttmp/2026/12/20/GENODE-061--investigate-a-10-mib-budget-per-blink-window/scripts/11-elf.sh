#!/bin/bash
# Run in the prepared source checkout. Keep a read-only copy of the launched ELF.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
dir="$s/../sources/local/deployed"
mkdir -p "$dir"
img=$(realpath "$s"/../../../19/GENODE-060--*/sources/local/mem62.img)
volume="$img?offset=$((512*$(sgdisk -i 3 "$img"|awk '/First sector:/ {print $3}')))"
dest=/depot/lab/bin/x86_64/blink_window/local/blink_window
bin=$dir/blink_window
if [[ ! -f $bin ]];then
    debugfs -R "dump $dest $bin" "$volume"
fi
digest=$(awk -v p="$dest" '$1==p {print $3}' "$s/../sources/image.txt")
test "$(sha256sum <"$bin"|cut -d' ' -f1)" = "$digest"
echo "$digest"
readelf -lhW "$bin" |grep -E '^  (Type:|LOAD|DYNAMIC)'
readelf -SW "$bin" | grep -E ' (\.dynamic |\.data|\.bss|\.rela|\.got|\.init_array|\.fini_array)'
readelf -rW "$bin" |awk '/R_X86_64_/ {types[$3]++} END {for(t in types) print t,types[t]}' |sort
lib=$dir/worker_libc.lib.so
src=/depot/lab/raw/fleet/local/worker_libc.lib.so
if [[ ! -f $lib ]];then debugfs -R "dump $src $lib" "$volume";fi
test "$(sha256sum <"$lib"|cut -d' ' -f1)" = "$(awk -v p="$src" '$1==p {print $3}' "$s/../sources/image.txt")"
python3 - "$bin" "$lib" <<'PY'
from pathlib import Path
import subprocess as sp, sys


def symbols(path, option):
    lines = sp.check_output(['nm', '-D', option, path], text=True).splitlines()
    return {line.split()[-1] for line in lines if line.strip()}


binary, libc = sys.argv[1:]
external = symbols(binary, '--undefined-only')
matched = external & symbols(libc, '--defined-only')
print('undefined', len(external), 'exported by slab libc', len(matched),
      'pthread_*', sum(name.startswith('pthread_') for name in matched))
print('symbol intersection only, not provider resolution or calls')
print(' '.join(sorted(matched)))
sections = sp.check_output(['readelf', '-SW', binary], text=True).splitlines()
line, = [s for s in sections if '] .data.rel.ro ' in s]
_, _, va, _, size, *_ = line.split(']')[1].split()
lo, n = int(va, 16), int(size, 16)
# Only whole 4 KiB pages interior to this section.
pages = set(range((lo + 4095)//4096, (lo + n)//4096))
targets = set()
for s in sp.check_output(['readelf', '-rW', binary], text=True).splitlines():
    if 'R_X86_64_' not in s:
        continue
    addr, _, kind, *_ = s.split()
    assert kind in ('R_X86_64_64', 'R_X86_64_GLOB_DAT', 'R_X86_64_JUMP_SLOT')
    addr = int(addr, 16)
    if lo <= addr < lo + n:
        targets.update((addr//4096, (addr+7)//4096))
print('data.rel.ro full pages', len(pages), 'with dynamic targets', len(pages & targets),
      'without targets', len(pages-targets), 'bytes', 4096*len(pages-targets))
PY
