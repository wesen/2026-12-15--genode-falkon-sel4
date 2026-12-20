#!/usr/bin/env python3
"""Recalculate static and multi-view tables using only checked-in evidence (no guest, no PIL)."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import json
import sys
from documents import document

ticket = Path(__file__).resolve().parents[1]
out = ticket / 'sources'
sys.path.insert(0, str(next(ticket.parents[1].glob('17/GENODE-010--*/scripts/10-serial'))))
from fleet_db import children

MiB = 2**20
static = json.loads((out / 'static.json').read_text())
assert static['failed_html'] == document('noscript')
print('case       HTML bytes   UI MiB  caps   first PA MiB')
for sample in static['measurements']:
    data = document(sample['case']).encode()
    assert len(data) == sample['html_bytes'] and sha256(data).hexdigest() == sample['sha256']
    ui, worker = list(children(sample['report']))
    pa = int(re.search(r'PA backing_kib=(\d+)', '\n'.join(sample['trace'])).group(1))
    assert ui[0] == 'tasks_ui' and worker[0] == 'tasks'
    print('%-10s %10d %8.3f %5d %14.3f' % (sample['case'], len(data), ui[4]/MiB, ui[5], pa/1024))
assert len({s['interior'] for s in static['measurements'][-3:]}) == 1

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('--series', help='replay two additional independent view curves')
args = cli.parse_args()
original = json.loads((out / 'views.json').read_text())
if args.series:
    out = out / 'startup' / args.series
runs = json.loads((out / 'views.json').read_text())
for kind, series in runs.items():
    print('\n' + kind + '   RAM in MiB. Shell and external UI children are separate.')
    print('step n  layers   shell caps       wm  views caps  workers   UI-total   UI growth')
    stages = series['stages']
    external = kind in ('split', 'studio')
    sequence = [0, 1, 2, 4, 6] if external else [0, 1, 2, 4, 6, 1, 0]
    assert [s['count'] for s in stages] == sequence
    baseline = stages[0]['samples'][-1][1]
    known = {}
    for i, sample in enumerate(stages):
        n, layers = sample['count'], sample['layers']
        assert i == sample['step'] and layers == (0 if kind == 'flat' else n)
        png = out / 'screenshots' / f'{kind}-{i}.png'
        if i == 4 or (kind == 'shared' and i in (0, 1, 6)):
            assert sha256(png.read_bytes()).hexdigest() == sample['png']
        marker = f"M61 scene step={0 if external else i} n={n} layers={layers}"
        events = series['events']
        index = max(k for k, line in enumerate(events) if marker in line)
        frame = next(line for line in events[index+1:] if line.startswith('DESK frame='))
        assert frame.endswith(f'layers={layers}')
        assert sample['samples'][-1][0] == (0 if external else i)
        assert len(sample['tiles']) == n
        if kind != 'studio':
            assert sample['screen'] == original['shared']['stages'][i]['screen'], (kind, i)
        if args.series:
            before = original[kind]['stages'][i]
            assert before['tiles'] == sample['tiles'], (kind, i, 'different pixels in tile')
        _, shell, caps, wm, _, _, _ = sample['samples'][-1]
        assert shell and caps and wm
        kids = list(children(sample.get('report', '')))
        views = [k for k in kids if k[1] == 'blink_window']
        workers = [k for k in kids if k[1] == 'js_service']
        assert len(views) == len(workers) == (n if external else 0)
        for child in kids:
            assert known.setdefault(child[0], child[:4]) == child[:4]
        ui = sum(c[4] for c in views)
        handles = sum(c[5] for c in views)
        service = sum(c[4] for c in workers)
        total = shell + ui
        print('%4d %d %7d %7.3f %4d %8.3f %6.2f %4d %8.3f %10.3f %+11.3f' % (
            i, n, layers, shell / MiB, caps, wm / MiB, ui / MiB, handles,
            service / MiB, total / MiB, (total - baseline) / MiB))
        if n == 1 and i == 1:
            one = total
        if n == 6:
            six = total
    print('Mean incremental UI charge (1 to 6): %.4f MiB per added panel' % ((six-one)/5/MiB))
    if external:
        if kind == 'studio':
            assert len({line.split()[3] for line in series['events']
                        if line.startswith('blink Studio view ') and 'generation=0' in line}) == 6
        assert len({line.split(' id=')[0] for line in series['events']
                    if line.startswith('DESK mounted fleet/')}) == 6
    else:
        assert stages[0]['screen'] == stages[-1]['screen']
if args.series:
    print('\nAll independent card and Studio tiles match the original pixels at corresponding counts.')
else:
    print('\nAll shared, flat and independent card screenshots match at corresponding counts.')
