#!/usr/bin/env python3
"""Count the attached pages of all 128 KiB dataspaces in each window, by address range.

Blink's allocator obtains dataspaces of this size and attaches each 4 KiB page separately.
Other users of this size attach a dataspace as a whole. They are in other ranges.
usage: 17-attachments.py [RUN-DIRECTORY] (default: the current directory)
"""
import os, sys
from pathlib import Path

run = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
group = {}
for p in Path('/proc').glob('[0-9]*'):
    try:
        if (p / 'cwd').resolve() == run:
            group[p] = (p / 'cmdline').read_bytes().replace(b'\0', b' ').decode().strip()
    except OSError:
        pass
core = next(p for p, name in group.items() if name == './core')
pieces = set()
for fd in (core / 'fd').iterdir():
    try:
        info = fd.stat()
    except OSError:
        continue
    if info.st_size == 128 * 1024:
        pieces.add(info.st_ino)
for p, name in sorted(group.items(), key=lambda x: int(x[0].name)):
    ranges = {} # by 512 MiB of address space, the size and alignment of the allocator's pool
    for line in (p / 'maps').read_text().splitlines():
        area, access, _, _, inode = line.split()[:5]
        if int(inode) in pieces:
            begin, end = (int(x, 16) for x in area.split('-'))
            r = ranges.setdefault((begin >> 29 << 29, access), [0, 0])
            r[0] += (end - begin) // 4096
            r[1] += 1
    for (base, access), (pages, mappings) in sorted(ranges.items()):
        if pages > 100:
            print(f'{name}: {base:#x} {access} {pages} pages in {mappings} mappings')
