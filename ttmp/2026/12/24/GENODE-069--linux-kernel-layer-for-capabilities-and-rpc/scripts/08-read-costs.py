#!/usr/bin/env python3
"""Median, lowest and highest of the rounds in a log of 04-guest.sh costs."""
import re, statistics, sys
rows = {}
for line in open(sys.argv[1]):
    m = re.match(r'COST (\S+)\s+(\S+)\s+p50\s+([\d.]+) us\s+p99\s+([\d.]+)', line)
    if m:
        rows.setdefault(m[1], {}).setdefault(m[2], []).append((float(m[3]), float(m[4])))
places = ('one-cpu', 'two-cpus', 'busy-cpu')
print(f"{'':12}" + ''.join(f'{p:>30}' for p in places))
for name, by in rows.items():
    cells = []
    for p in places:
        mid = [a for a, _ in by[p]]
        cells.append(f"{statistics.median(mid):6.2f} ({min(mid):.2f}-{max(mid):.2f}) p99 {statistics.median(b for _, b in by[p]):5.1f}")
    print(f'{name:12}' + ''.join(f'{c:>30}' for c in cells))
