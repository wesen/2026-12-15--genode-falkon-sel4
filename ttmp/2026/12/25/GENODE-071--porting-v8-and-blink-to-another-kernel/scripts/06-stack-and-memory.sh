#!/bin/bash
# Which stack do V8 and Blink need, and what does an empty V8 cost?
# usage: 06-stack-and-memory.sh DESKTOP OUT
set -uo pipefail
desktop=$(realpath "$1") here=$(dirname "$(realpath "$0")"); cd "$2"
deep='let n = 0; function f() { n++; f(); } try { f() } catch (e) { e.message + ", depth " + n }'
v8() { ( ulimit -s "$1"; ./v8-static "$desktop/icudtl.dat" "$2" "${3:---jitless}" 2>/dev/null | head -1; exit "${PIPESTATUS[0]}" ); echo "  -> exit $?"; }
echo "V8, usual script, stack 256 KiB";                    v8 256 "[1,2,3].map(x => x * x).join()"
echo "V8, endless recursion, stack 8 MiB";                 v8 8192 "$deep"
echo "V8, endless recursion, stack 256 KiB";               v8 256 "$deep"
echo "V8, endless recursion, 256 KiB, --stack-size=160";   v8 256 "$deep" --stack-size=160
for kib in 128 256 512 1024; do
    ( ulimit -s $kib; BLINK_JITLESS=1 ./blink-minimal "$desktop" "$here/page.html" /dev/null > /dev/null 2>&1 )
    echo "Blink, page.html, stack $kib KiB -> exit $?"
done
echo "V8 with the script 1+1:"
/usr/bin/time -f '  %M KiB resident, %U s user' ./v8-static "$desktop/icudtl.dat" 1+1 2>&1 | grep -v '^==\|Warning'
gdb -v > /dev/null 2>&1 && gdb -q -batch -ex 'catch syscall exit_group' -ex run -ex 'python
import re
pid = gdb.selected_inferior().pid
t = open(f"/proc/{pid}/smaps").read()
area = re.split(r"\n(?=[0-9a-f]+-[0-9a-f]+ )", t)
kib = lambda a, k: int(re.search(k + r":\s+(\d+)", a)[1])
print("  private and written:", sum(kib(a, "Private_Dirty") for a in area), "KiB")' --args ./v8-static "$desktop/icudtl.dat" 1+1 2>/dev/null | grep written
