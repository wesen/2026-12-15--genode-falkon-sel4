#!/usr/bin/env python3
"""Replay the memory calls of a strace file and say which operations a kernel needs.

usage: 05-memory-calls.py TRACE

Only calls after the line "== start" count. Every page has one of three states:
reserved (PROT_NONE), readable or writable. Areas from before the mark, such as
the heap of malloc, are known only from their first call after it.
"""
import collections
import re
import sys

PAGE = 4096
call = re.compile(r'^\d+ +(?:\d\S* )?(mmap|munmap|mprotect|madvise|brk|mremap|clone3?)\((.*)\) += (\S+)')
size = lambda n: f'{n / 2**30:.1f} GiB' if n >= 2**30 else f'{n / 2**20:.1f} MiB' if n >= 2**20 else f'{n // 1024} KiB'

pages, reserved = {}, []      # page -> state; areas that began without access
areas, count = [], collections.Counter()

def state_of(p):
    return pages.get(p) or ('none' if any(a <= p < b for a, b in reserved) else 'unknown')

detail = collections.defaultdict(collections.Counter)
peak = now = 0
started = False

def whole_lines(path):
    """strace splits a call into two lines when another thread runs in between."""
    begun = {}
    for line in open(path, errors='replace'):
        pid = line.split(None, 1)[0]
        if line.rstrip().endswith('<unfinished ...>'):
            begun[pid] = line[:line.rindex('<unfinished')].rstrip()
        elif m := re.match(r'\d+ +<\.\.\. \w+ resumed>(.*)', line):
            yield begun.pop(pid, pid + ' ') + m[1]
        else: yield line

for line in whole_lines(sys.argv[1]):
    if '== start' in line: started = True
    if '== end' in line: break
    m = call.match(line)
    if not started or not m: continue
    name, args, result = m[1], m[2].split(', '), m[3]
    if result.startswith('-1') or result == '?':
        count[f'{name} failed'] += 1
        continue
    if name == 'mmap':
        start, length, prot, flags = int(result, 16), int(args[1]), args[2], args[3]
        kind = 'reserve' if prot == 'PROT_NONE' else 'file' if 'MAP_ANONYMOUS' not in flags else 'memory'
        if 'MAP_FIXED' in flags: kind += ' at a fixed address inside an area'
        elif args[0] != 'NULL': kind += ' with a wish for the address'
        if 'PROT_EXEC' in prot: kind += ', EXECUTABLE'
        count[f'mmap: {kind}'] += 1
        detail[f'mmap: {kind}'][size(length)] += 1
        n = (length + PAGE - 1) // PAGE
        if 'MAP_FIXED' not in flags: areas.append((start // PAGE, n))
        if prot == 'PROT_NONE' and 'MAP_FIXED' not in flags: # a page without an entry is reserved
            reserved.append((start // PAGE, start // PAGE + n))
            continue
        for p in range(start // PAGE, start // PAGE + n):
            now += (prot != 'PROT_NONE') - (state_of(p) not in ('none', 'unknown'))
            pages[p] = 'none' if prot == 'PROT_NONE' else prot
    elif name in ('munmap', 'mprotect', 'madvise'):
        first, n = int(args[0], 16) // PAGE, (int(args[1]) + PAGE - 1) // PAGE
        if name == 'munmap':
            whole = (first, n) in areas
            kind = 'a whole area' if whole else 'a part of an area'
            for p in [p for p in pages if first <= p < first + n] if n > 1 << 16 else range(first, first + n):
                now -= pages.pop(p, 'none') != 'none'
        elif name == 'mprotect':
            old = {state_of(p) for p in range(first, first + n)}
            state = lambda s: {'none': 'reserved', 'PROT_NONE': 'reserved'}.get(s, s.replace('PROT_', '').replace('|', '+'))
            kind = f"{'/'.join(sorted(state(o) for o in old))} -> {state(args[2])}"
            for p in range(first, first + n):
                now += (args[2] != 'PROT_NONE') - (state_of(p) not in ('none', 'unknown'))
                pages[p] = 'none' if args[2] == 'PROT_NONE' else args[2]
        else: kind = args[2]
        count[f'{name}: {kind}'] += 1
        detail[f'{name}: {kind}'][size(n * PAGE)] += 1
    else: count[name] += 1
    peak = max(peak, now)
for k, n in sorted(count.items()):
    common = ', '.join(f'{c} x {s}' for s, c in detail[k].most_common(5))
    print(f'{n:5}  {k:62} {common}')
print(f'largest reservations: {", ".join(size(n * PAGE) for _, n in sorted(areas, key=lambda a: -a[1])[:6])}')
print(f'highest amount of accessible memory from mmap: {size(peak * PAGE)}')
print(f'EXECUTABLE memory requested: {"yes" if any("EXEC" in k for k in count) else "no"}')
