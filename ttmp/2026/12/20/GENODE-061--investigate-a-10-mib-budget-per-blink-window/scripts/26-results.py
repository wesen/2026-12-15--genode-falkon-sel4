#!/usr/bin/env python3
"""Replay tracked startup measurements and export aggregate Tap rows only.

python3 -B 26-results.py profiles
python3 -B 26-results.py trials stockapp fixedapp
Use --tap RUN for line-delimited events. One named run per imported group.
"""
from pathlib import Path
import argparse
import json
import runpy

api = runpy.run_path(str(Path(__file__).with_name('16-ledger.py')))
series, stages, ui, fields = [api[k] for k in ('series', 'stages', 'ui', 'fields')]


def emit(kind, **data):
    if args.tap:
        print(json.dumps(dict(type='startup61.'+kind, run=args.tap, data=data),
                         separators=(',', ':')))


def total(row):
    return {label: row.get(key, 0) for key, label in (
        ('heap', 'Malloc store'), ('stacks', 'Pthreads'), ('raster', 'Private pixels'),
        ('anon', 'Anonymous'), ('pa', 'PartitionAlloc'), ('code', 'V8 code'), ('data', 'V8 data'))}


def profiles():
    print_header = not args.tap
    tests = [('Tasks', 'traceapp', 'A1'), ('Color', 'traceapp', 'D1'),
             ('Blank', 'trace', 'Hempty'), ('Text', 'trace', 'Hplain'), ('Grid', 'trace', 'Hgrid')]
    for case, key, name in tests:
        run = series(key)['runs'][name]
        cuts = stages(run)
        assert cuts[0]['stage'] == 'loaded' and all('heap' in c for c in cuts)
        loaded = cuts[0]['used']
        seen, prev = set(), 0
        for c in cuts:
            step = c['stage']
            if step not in seen:
                emit('cut', case=case, step=step, seq=len(seen), pd=c['used'],
                     delta=c['used']-prev, heap=c['heap'], anon=c['anon'], pa=c.get('pa', 0))
                seen.add(step)
            prev = c['used']
        assert {'surface','core','isolate','context','document','paint','tile','idle'} <= seen
        idle = [c for c in cuts if c['stage']=='idle']
        for label, check in run['checkpoints'].items():
            actual = idle[check['idle'] - 1]
            assert ui(check)[0] == actual['used'] == actual['js']['pd'], (case,label)
        at = run['checkpoints']['after' if name in ('A1','D1') else 'static']
        saved = series('entryapp' if name in ('A1','D1') else 'entry')['runs'][name]
        ref = saved['checkpoints']['after' if name in ('A1','D1') else 'static']
        assert run['inputs'] == saved['inputs'] and at['interior'] == ref['interior']
        c = idle[at['idle']-1]
        account = {'At entry': loaded, **total(c)}
        account['Other'] = c['used'] - sum(account.values())
        assert sum(account.values()) == c['used'] and min(account.values()) >= 0
        assert c['objects'] <= c['chunks'] <= c['heap'] and c['direct'] <= c['anon']
        for label, size in account.items():
            if size:
                emit('account', case=case, owner=label, amount=size)
        emit('sample', case=case, pd=c['used'], js=c['js']['used'], physical=c['js']['physical'],
             code=c['code'], heap=c['heap'], objects=c['objects'], chunks=c['chunks'],
             anon=c['anon'], raster=c['raster'], pa=c['pa'], stacks=c['stacks'],
             other=account['Other'], threads=c['threads'], entry=loaded, caps=c['caps'])
        if not args.tap:
            labels = ['At entry','Malloc store','Anonymous','Pthreads','PartitionAlloc','V8 code',
                      'Private pixels','Other']
            if print_header:
                print('All in KiB. JS used and malloc chunks are nested. Other excludes entry.')
                print('case      charge   entry    heap    anon   stack      PA    code  raster   other  JS used   chunks')
                print_header = False
            print(f"{case:8}"+''.join(f'{n/1024:8.0f}' for n in (c['used'],*[account[k] for k in labels])),
                  f"{c['js']['used']/1024:8.1f} {c['chunks']/1024:8.1f}")


def trials(names):
    stock = series('stockapp')
    ref = stock['runs']['A1']
    if not args.tap:
        print('series       entry KiB  after KiB  saved KiB   zoom KiB   back KiB  caps  full matches')
    for name in names:
        src = series(name)
        r = src['runs']['A1']
        assert ref['inputs'] == r['inputs']
        for path, digest in stock['files'].items():
            if path.endswith(('.pak', '.dat')):
                assert src['files'][path] == digest, path
        assert r['warnings']['weak_symbols'] == ref['warnings']['weak_symbols']
        assert not r['warnings']['rejected']
        samples = r['checkpoints']
        assert samples.keys() == ref['checkpoints'].keys()
        screens = sum(item['screen'] == ref['checkpoints'][k]['screen'] for k, item in samples.items())
        tiles = sum(item['interior'] == ref['checkpoints'][k]['interior'] for k, item in samples.items())
        loaded, = [fields(s)['used'] for s in r['trace'] if s.startswith('PD61 stage=loaded ')]
        (a,_), (b,caps), (z,_), (back,_) = [ui(samples[k]) for k in ('before','after','zoom','restore')]
        delta = ui(ref['checkpoints']['after'])[0] - b
        cuts = stages(r)
        if samples['after']['idle']:
            idle = [c for c in cuts if c['stage']=='idle'][samples['after']['idle']-1]
            assert idle['used'] == b
        if src['options'].get('allocator'):
            line = [s for s in r['trace'] if s.startswith('STORE61 stage=idle ')][samples['after']['idle']-1]
            events = fields(line)
            assert events['requested'] - events['returned'] == idle['heap']
            emit('store', build=name, **events, backing=idle['heap'], chunks=idle['chunks'],
                 workers=idle['threads'], caps=caps, charge=b)
        emit('trial', build=name, entry=loaded, before=a, charge=b, zoom=z, restored=back,
             saved=delta, caps=caps, matches=screens, crops=tiles, unmap=r['warnings']['munmap'])
        if not args.tap:
            print(f'{name:13}{loaded//1024:9}{b//1024:11}{delta//1024:11}{z//1024:11}{back//1024:11}'
                  f'{caps:6}   {screens}/{len(samples)}   interiors {tiles}/{len(samples)}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tap')
    cli.add_argument('action', choices=['profiles','trials'])
    cli.add_argument('series', nargs='*')
    args = cli.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O for checks')
    if args.action == 'profiles':
        profiles()
    else:
        assert args.series
        trials(args.series)
