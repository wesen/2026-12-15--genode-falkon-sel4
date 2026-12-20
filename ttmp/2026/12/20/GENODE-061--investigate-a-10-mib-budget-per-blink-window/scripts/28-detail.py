#!/usr/bin/env python3
"""Read saved Blink partition dumps and CppHeap/V8 space observations.

The three Blink roots do not necessarily own the entire Genode PA pool.
The same addresses can back an engine statistic and a lower-level counter.
Run without --tap for a local human-readable report.
"""
import argparse
import json
from pathlib import Path
import runpy

api = runpy.run_path(str(Path(__file__).with_name('16-ledger.py')))
fields = api['fields']


def detail(run, label):
    point = next(run[group][label] for group in ('checkpoints','fill','cycle') if label in run.get(group,{}))
    view = api['ui'](point)
    idle = point['idle']
    assert idle > 0
    count = 0
    roots, spaces, maps = {}, {}, {}
    for text in run['trace']:
        if text.startswith('PD61 '):
            if count == idle:
                break
            if text.startswith('PD61 stage=idle '):
                count += 1
            continue
        if count != idle:
            continue
        # JSHEAP closes the current engine sample. A pressure key can
        # immediately print its own roots, before the next PD61 heartbeat.
        if text.startswith('JSHEAP window '):
            break
        if text.startswith('PA61 stage=sample '):
            name = text.split('root=')[1].split()[0]
            assert name not in roots
            roots[name] = fields(text)
        if text.startswith('VM61 '):
            name = text.split('space=')[1].split()[0]
            assert name not in spaces
            spaces[name] = fields(text)
        if text.startswith('MAP61 ') and not maps:
            maps = fields(text)
    assert set(roots) == {'fast_malloc','array_buffer','buffer'} and 'cppgc' in spaces
    cppgc = spaces.pop('cppgc')
    cuts = [p for p in api['stages'](run) if p['stage']=='idle']
    c = cuts[idle - 1]
    assert view[0] == c['used'] == c['js']['pd']
    # V8 spaces and overall stats are consecutive API calls. Report the
    # actual difference, since their samples need not be simultaneous.
    used = sum(v['used'] for v in spaces.values())
    gap = used - c['js']['used']
    pa = {key:sum(r[key] for r in roots.values()) for key in ('committed','active','resident','allocated','empty')}
    if maps:
        sizes = [maps[k] for k in ('bytes','k8','k16','k32','k64','k128')]
        assert sizes == sorted(sizes)
        assert maps['actual'] == c['pa']
        assert maps['actual'] == maps['k'+str(maps['unit']//1024)]
    return c, roots, pa, cppgc, spaces, gap, maps


def event(name, data):
    print(json.dumps(dict(type='startup61.'+name, run=args.tap, data=data), separators=(',',':')))


def case(name, app, run):
    phase = 'static' if app.startswith('H') else 'after'
    c, roots, pa, cppgc, spaces, gap, maps = detail(run, phase)
    if args.tap:
        event('engines', dict(build=name,doc=app,pd=c['used'],pa=c['pa'],active=pa['active'],
                              committed=pa['committed'],cpp=cppgc['used'],js=c['js']['used'],
                              jsPhysical=c['js']['physical'],gap=gap))
        if maps:
            event('map',dict(build=name, doc=app, **maps))
        return
    print(f'{name}/{app} at {phase}, bytes. PD {c["used"]}, caps {c["caps"]}, PA backing {c["pa"]}')
    if maps:
        print('  Genode PA occupied groups',json.dumps(maps,sort_keys=True))
    print('  Blink root          active     allocated     committed    resident       max alloc')
    for root, r in roots.items():
        print(f'  {root:17}'+''.join(f'{r[key]:13}' for key in ('active','allocated','committed','resident','max')))
    print('  space                       used      capacity      physical')
    for key, row in [('cppgc',cppgc),*spaces.items()]:
        if row['used'] or row['capacity']:
            print(f'  {key:22}'+''.join(f'{row[k]:13}' for k in ('used','capacity','physical')))
    print('  JS used',c['js']['used'],'sum of V8 space sizes minus JS used',gap)
    print('  Sum of three Blink roots',json.dumps(pa,sort_keys=True))
    print('  Genode tracked anonymous backing',c['anon'],'libc heap backing',c['heap'],'rounded chunks',c['chunks'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tap')
    cli.add_argument('series', nargs='+')
    args = cli.parse_args()
    for name in args.series:
        for app, run in api['series'](name)['runs'].items():
            case(name, app, run)
