#!/usr/bin/env python3
"""Show from a log of 04-guest.sh suite whether the scheduler had an effect."""
import json, sys
case = None
for line in open(sys.argv[1]):
    if line.startswith('CASE '):
        case = line.split()[1]
    if line.startswith('{"version"'):
        r = json.loads(line)
        print(f"{case:10} {r['transport']:6} {r['policy']:7} p50 {r['p50_ns']/1e3:7.1f} us  p99 {r['p99_ns']/1e3:7.1f} us  "
              f"peer next {r['class_adjacent']:3}/{r['class_opportunities']:3}  asked for the front {r['head']:3}  "
              f"longest gap of the competitor {r['probe_gap_ns']/1e6:5.2f} ms")
