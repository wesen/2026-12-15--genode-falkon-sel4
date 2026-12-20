#!/usr/bin/env python3
"""Account for private ELF storage in one GENODE-061 x86-64 Blink link.

Use the unstripped program and the stripped program from the same link.
Refuse to borrow names from an adjacent build. Stream the full symbol table.
"""
from collections import Counter
from hashlib import file_digest
from pathlib import Path
import argparse
import re
import subprocess as sp


def loads(file):
    text = sp.check_output(['readelf', '-Wl', file], text=True)
    return [row.split() for row in text.splitlines() if row.lstrip().startswith('LOAD ')]


def match(symbols, deployed):
    headers = loads(symbols)
    if headers != loads(deployed):
        raise SystemExit('load program headers differ')
    with symbols.open('rb') as a, deployed.open('rb') as b:
        for row in headers:
            pos, length = int(row[1], 16), int(row[4], 16)
            a.seek(pos)
            b.seek(pos)
            while length:
                # A block at a time, preserving the partial last read.
                n = min(length, 1 << 20)
                buf = a.read(n)
                if len(buf) != n or buf != b.read(n):
                    raise SystemExit('load segment contents differ')
                length -= n
        b.seek(0)
        print('Verified all loadable bytes for', file_digest(b, 'sha256').hexdigest())
    rw, = [row for row in headers if 'W' in ''.join(row[6:-1])]
    assert int(rw[-1], 16) == 4096 and int(rw[2], 16) % 4096 == 0
    return int(rw[2], 16), int(rw[5], 16)


def category(name):
    for p, label in (('_ZTV', 'vtable'), ('_ZTC', 'construction vtable'),
                     ('_ZTT', 'VTT'), ('_ZTI', 'RTTI'), ('_ZGV', 'initialization guard')):
        if name.startswith(p):
            return label
    return 'other objects'


def measure(symbols, deployed, top):
    lo, length = match(symbols, deployed)
    backing = (length + 4095) // 4096 * 4096
    print(f'Writable LOAD memory {length} B, rounded {backing} B')
    segments = {}
    text = sp.check_output(['readelf', '-SW', symbols], text=True)
    for row in text.splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\.\S+)\s+\S+\s+(\w+)\s+\w+\s+(\w+)\s+\w+\s+(\S+)', row)
        if not m or 'A' not in m[5]:
            continue
        start, size = int(m[3], 16), int(m[4], 16)
        if not size or not (lo <= start < lo + length or m[2] == '.fixed61'):
            continue
        assert m[2] == '.fixed61' or start + size <= lo + length
        segments[m[1]] = (m[2], start, size, [])
    assert segments
    inside = sum(n for name, _, n, _ in segments.values() if name != '.fixed61')
    assert inside <= length
    print('Section gaps and final page padding', backing - inside, 'B')

    # Only non-empty static OBJECT definitions. Do not count dynamic aliases twice.
    with sp.Popen(['readelf', '-Ws', symbols], text=True, stdout=sp.PIPE) as process:
        table = False
        for row in process.stdout:
            if row.startswith('Symbol table '):
                table = "'.symtab'" in row
                continue
            if not table or ' OBJECT ' not in row:
                continue
            fields = row.split(maxsplit=7)
            if len(fields) < 8 or fields[6] not in segments:
                continue
            _, addr, count, _, _, _, idx, name = fields
            n = int(count, 0)
            if n:
                _, start, size, values = segments[idx]
                a = int(addr, 16)
                assert start <= a and a + n <= start + size
                values.append((a, n, name.strip()))
    assert process.returncode == 0 and any(v for _, _, _, v in segments.values())
    for name, start, size, values in segments.values():
        label = 'RX' if name == '.fixed61' else 'RW'
        print(f'{name:18} {label} {size:8} B')
        # Byte union. Coalesce aliases of the same category, and show overlap
        # of different categories separately rather than picking one label.
        events = []
        for a, n, symbol in values:
            kind = category(symbol)
            events.extend([(a, kind, 1), (a + n, kind, -1)])
        running, counted = Counter(), Counter()
        prev = start
        for pos, kind, delta in sorted(events):
            if pos > prev and running:
                group = next(iter(running)) if len(running) == 1 else 'overlap'
                counted[group] += pos - prev
            running[kind] += delta
            if not running[kind]:
                del running[kind]
            prev = pos
        assert not running and sum(counted.values()) <= size
        counted['unclassified'] = size - sum(counted.values())
        for kind, n in counted.most_common():
            if n:
                print(f'    {kind:24} {n:8} B')
        if top and values:
            samples = sorted(values, key=lambda t: (-t[1], t[0], t[2]))[:top]
            encoded = ''.join(v[2] + '\n' for v in samples)
            names = sp.check_output(['c++filt'], text=True, input=encoded).splitlines()
            assert len(names) == len(samples)
            for (_, n, _), decoded in zip(samples, names):
                print(f'    example {n:8} B {decoded}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('symbols', type=Path)
    parser.add_argument('deployed', type=Path)
    parser.add_argument('--top', type=int, default=0, help='show this many largest symbols per section')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O for checks')
    measure(args.symbols, args.deployed, args.top)
