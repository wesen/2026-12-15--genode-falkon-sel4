#!/usr/bin/env python3
"""Reconcile images, per-PD charges and visual evidence across GENODE-061 experiments."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here / '16-ledger.py'))
children, fields, ui = (api[k] for k in ('children', 'fields', 'ui'))
out = api['out']
MiB = 1 << 20


def emit(topic, **data):
    if args.tap:
        print(json.dumps(dict(run=args.tap, type='startup61.' + topic, data=data), separators=(',', ':')))


def growth(name):
    path = out if name == 'original' else out / 'startup' / name
    base = json.loads((out / 'views.json').read_text())
    records = json.loads((path / 'views.json').read_text())
    for mode, group in records.items():
        if name != 'original':
            assert mode in ('split', 'studio')
        expected = base[mode]
        for key in ('html_override', 'view_sha256', 'package_sha256'):
            assert group[key] == expected[key]
        points = group['stages']
        assert [p['count'] for p in points] == [p['count'] for p in expected['stages']]
        if not args.tap:
            print(f'{name} / {mode}, MiB   N   Atlas   clients  workers  total UI   delta UI    WM   UI client caps')
        identities = {}
        for i, item in enumerate(points):
            n = item['count']
            reference = expected['stages'][i]
            assert item['tiles'] == reference['tiles'] and len(item['tiles']) == n
            if i == 4:
                png = path / 'screenshots' / (mode + '-4.png')
                assert hashlib.sha256(png.read_bytes()).hexdigest() == item['png']
            last = item['samples'][-1]
            shell, wm = last[1], last[3]
            workers = clients = caps = processes = 0
            for kid in children(item.get('report','')):
                assert identities.setdefault(kid[0], kid[:4]) == kid[:4]
                if kid[1] == 'blink_window':
                    clients += kid[4]
                    caps += kid[5]
                    processes += 1
                else:
                    assert kid[1] == 'js_service'
                    workers += kid[4]
            assert processes == (n if mode in ('split','studio') else 0)
            total = shell + clients
            if i == 0:
                empty = total
            if i == 1:
                single = total
            if i > 4:
                # The two teardown observations belong only to the shared controls.
                continue
            emit('growth', build=name, mode=mode, n=n, atlas=shell, wm=wm, windows=clients, workers=workers,
                 total=total, delta=total-empty, caps=caps, screen=int(item['screen']==reference['screen']))
            if not args.tap:
                print(f'{n:3d}'+''.join(f'{b/MiB:9.3f}' for b in
                      (shell, clients, workers, total, total-empty, wm))+f'{caps:6d}')
            if i == 4:
                assert n == 6
                slope = (total-single)/(n-1)
                emit('six', build=name, mode=mode, atlas=shell, windows=clients, workers=workers,
                     total=total, caps=caps, slope=round(slope))
                if not args.tap:
                    print(f'Incremental UI 1 to 6: {slope/MiB:.4f} MiB per view. '
                          f'Same six-tile frame: {item["screen"] == reference["screen"]}')


def visual(name):
    info = api['series'](name)
    control = api['series']('stockapp')
    ref = control['runs']['A1']
    for path, digest in control['files'].items():
        if path.endswith(('.pak','.dat')):
            assert info['files'][path] == digest, path
    for app, record in info['runs'].items():
        assert app.startswith('A')
        for k in ('html_override','view_sha256','package_sha256'):
            assert record['inputs'][k] == ref['inputs'][k]
        assert record['warnings']['weak_symbols'] == ref['warnings']['weak_symbols']
        assert record['warnings']['rejected'] == 0
        samples = record['checkpoints']
        assert samples.keys() == ref['checkpoints'].keys()
        amounts = {}
        for key, sample in samples.items():
            baseline = ref['checkpoints'][key]
            assert all(sample[k] == baseline[k] for k in ('interior','screen')), (name,app,key)
            view, worker = list(children(sample['report']))
            assert view[:4] == ['tasks_ui','blink_window','1','2']
            assert worker[:4] == ['tasks','js_service','1','1']
            amounts[key] = view[4]
        a, caps = ui(samples['after'])
        frames = [fields(row) for row in record['trace'] if row.startswith('PRESENT ')]
        assert [f['frame'] for f in frames] == list(range(1,len(frames)+1))
        # Derive the edit by its row profile, not by the varying frame number.
        edits = [f for f in frames if (f['first'],f['past'],f['rows']) == (15,184,111)]
        assert len(edits) <= 1
        paint = edits[0]['raster_us']+edits[0]['publish_us'] if edits else None
        if args.tap:
            emit('verified', build=name, doc=app, **amounts, caps=caps, matches=len(samples))
        else:
            print(f'{name:14} {app:3}'+''.join(f'{amounts[k]/MiB:9.3f}' for k in ('before','after','zoom','restore'))+
                  f'{caps:6} {len(samples)} full  {paint if paint is not None else "no sparse match"}')


def audit(name):
    for tag, run in api['series'](name)['runs'].items():
        cuts = [c for c in api['stages'](run) if c['stage']=='idle']
        for label, point in run['checkpoints'].items():
            last = point.get('idle')
            if not last:
                continue
            start = point.get('idle_at_request')
            print(f'{name}/{tag} {label} parent={ui(point)[0]} idle at request={start} at response={last}')
            for i in range(max(1,(start or last)-1),last+1):
                c = cuts[i-1]
                stats = c.get('js', {})
                print(' ', i, 'child', c['used'], 'V8 sample PD',stats.get('pd'),
                      'PA',c.get('pa'),'anon',c['anon'],'diff',ui(point)[0]-c['used'])


def pressure(name):
    for app, run in api['series'](name)['runs'].items():
        points = {}
        for line in run['trace']:
            if line.startswith('JSHEAP '):
                phase = line.split()[1]
                if phase in ('before','collect','purge'):
                    assert phase not in points
                    points[phase] = fields(line)
        costs = [fields(line) for line in run['trace'] if line.startswith('PRESS59 ')]
        assert len(costs) == 1 and list(points) == ['before','collect','purge'], (app,points.keys())
        before, gc, purge = points.values()
        label = 'static' if app.startswith('H') else 'after'
        settled = ui(run['checkpoints'][label])[0]
        print(name, app, 'before, after GC, after PA purge, settled KiB',
              *(v//1024 for v in (before['pd'],gc['pd'],purge['pd'],settled)),
              'JS used bytes',before['used'],gc['used'],purge['used'],costs[0])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tap')
    cli.add_argument('check', choices=['growth','visual','pressure','audit'])
    cli.add_argument('series', nargs='+')
    args = cli.parse_args()
    if not __debug__:
        cli.error("run without -O for checks")
    if args.tap and args.check in ('audit','pressure'):
        cli.error('use the local report for this check')
    if not args.tap and args.check == 'visual':
        print('series         ID    before    after     zoom  restore  caps RGB    111-row edit, microseconds')
    for series in args.series:
        {'growth':growth,'visual':visual,'pressure':pressure,'audit':audit}[args.check](series)
