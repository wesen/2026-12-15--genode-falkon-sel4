#!/usr/bin/env python3
"""Compare the variants in a log of 03-guest.sh handover: median of the rounds, and their range."""
import re, statistics, sys
rows, order = {}, []
keys = ('p50', 'p99', 'p999', 'max', 'rate', 'hogs')
for line in open(sys.argv[1]):
    m = re.match(r'HANDOVER (\S+)\s+mode (\d)\s+p50\s+([\d.]+)\s+p99\s+([\d.]+)\s+p999\s+([\d.]+)\s+max\s+([\d.]+) us\s+([\d.]+) calls/s\s+hogs\s+([\d.]+) %(?:\s+next\s+([\d.]+))?', line)
    if m:
        if m[1] not in order:
            order.append(m[1])
        rows.setdefault((m[1], int(m[2])), []).append([float(x or 0) for x in m.groups()[2:]])
names = {0: 'hint', 1: 'this CPU', 2: 'handover'}
print(f"{'':9}{'':10}{'p50 us':>22}{'p99 us':>22}{'p99.9 us':>24}{'max us':>16}{'calls/s':>11}{'hogs %':>8}{'next %':>8}")
for name in order:
    for mode in range(3):
        r = rows.get((name, mode))
        if not r:
            continue
        cells = []
        for i in range(3):
            v = [x[i] for x in r]
            cells.append(f'{statistics.median(v):.2f} ({min(v):.2f}-{max(v):.2f})')
        mx = [x[3] for x in r]
        print(f"{name:9}{names[mode] if name != 'limit' else 'yield':10}{cells[0]:>22}{cells[1]:>22}{cells[2]:>24}"
              f"{f'{statistics.median(mx):.0f} ({max(mx):.0f})':>16}{statistics.median(x[4] for x in r):11.0f}{statistics.median(x[5] for x in r):8.1f}{statistics.median(x[6] for x in r):8.1f}")
