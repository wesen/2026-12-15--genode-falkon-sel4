#!/usr/bin/env python3
"""Inspect the dynamic writes in one x86-64 .data.rel.ro using the corresponding GNU link map."""
from bisect import bisect_left
from collections import Counter
from hashlib import file_digest
from pathlib import Path
import argparse
import subprocess as sp


def inspect(program, link_map):
    text = sp.check_output(['readelf', '-SW', program], text=True)
    row, = (r.split(']')[1].split() for r in text.splitlines() if '] .data.rel.ro ' in r)
    lo, size = int(row[2], 16), int(row[4], 16)
    relocs = sp.check_output(['readelf', '-rW', program], text=True)
    entries = {}
    for line in relocs.splitlines():
        if 'R_X86_64_' not in line:
            continue
        where, _, kind, _, symbol, *_ = line.split()
        address = int(where, 16)
        if lo <= address < lo + size:
            assert kind == 'R_X86_64_64' and address not in entries
            entries[address] = symbol
    addresses = sorted(entries)
    print('SHA256', file_digest(program.open('rb'), 'sha256').hexdigest())
    print('.data.rel.ro', hex(lo), size, 'bytes', len(entries), 'relocations')
    print('pure virtual targets', list(entries.values()).count('__cxa_pure_virtual'))
    with link_map.open() as lines:
        header = next(row for row in lines if row.startswith('.data.rel.ro ')).split()
        assert (lo, size) == (int(header[1], 16), int(header[2], 16))
        groups = Counter()
        seen = set()
        last = lo
        for line in lines:
            if line.startswith('.'):
                break
            if not line.startswith(' .data.rel.ro'):
                continue
            name, *parts = line.split()
            if not parts:
                parts = next(lines).split()
            a, b = int(parts[0], 16), int(parts[1], 16)
            assert last <= a and a + b <= lo+size
            last = a + b
            ix = addresses[bisect_left(addresses, a):bisect_left(addresses, a+b)]
            seen.update(ix)
            symbols = {entries[addr] for addr in ix}
            if name.startswith('.data.rel.ro.local'):
                assert not symbols
                owner = 'already local'
            elif name.startswith('.data.rel.ro._ZTV'):
                if symbols - {'__cxa_pure_virtual'}:
                    print('keep writable', Path(parts[2]).name, name, b, sorted(symbols))
                    owner = 'other imports in vtable'
                else:
                    owner = 'pure virtual only' if symbols else 'no dynamic target in vtable'
            else:
                owner = 'other'
            groups[owner] += b
    assert seen == set(entries) and sum(groups.values()) <= size
    for name, n in groups.most_common():
        print(f'{name:32} {n:9} B')
    print('alignment, other inputs', size-sum(groups.values()), 'B')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('program', type=Path)
    cli.add_argument('map', type=Path)
    args = cli.parse_args()
    inspect(args.program, args.map)
