#!/usr/bin/env python3
"""Check a program against the rules of Glimmung's loader (kernel/elf.c, read on
25 December 2026 at b928848): a fixed address, at most 16 headers, no page in two
segments. Also say which pages it could share instead of copying them.

usage: 08-loader-rules.py FILE...
"""
import struct
import sys

for path in sys.argv[1:]:
    b = open(path, 'rb').read()
    kind, machine, _, entry, phoff = struct.unpack_from('<HHIQQ', b, 16)
    phentsize, phnum = struct.unpack_from('<HH', b, 54)
    wrong, owner, copied, shared, tls = [], {}, 0, 0, None
    if kind != 2: wrong.append(f'type {kind}: position-independent, and nobody relocates it')
    if machine != 62: wrong.append(f'machine {machine}')
    if phentsize != 56 or phnum > 16: wrong.append(f'{phnum} program headers')
    for i in range(phnum):
        t, flags, offset, vaddr, _, filesz, memsz, _ = struct.unpack_from('<IIQQQQQQ', b, phoff + i * 56)
        if t == 3: wrong.append('it names an interpreter: not static')
        if t == 7: tls = memsz
        if t != 1: continue
        if vaddr < 0x10000: wrong.append(f'segment at {vaddr:#x}')
        n = 0
        for p in range(vaddr >> 12, (vaddr + memsz + 4095) >> 12):
            if p in owner: wrong.append(f'two segments share the page {p << 12:#x}')
            owner[p] = i; n += 1
        if not flags & 2 and filesz == memsz and (offset - vaddr) % 4096 == 0: shared += n
        else: copied += n
    print(f"{path}: {'accepted' if not wrong else '; '.join(dict.fromkeys(wrong))}. "
          f"{len(b) / 2**20:.1f} MiB; pages that can be shared {shared / 256:.1f} MiB, copied for each program "
          f"{copied / 256:.1f} MiB; thread-local {tls} bytes")
